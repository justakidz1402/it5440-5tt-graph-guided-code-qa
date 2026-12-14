# Phiếu bằng chứng đủ — bản đọc
Cùng mã dòng với tệp CSV. Chỉ điền điểm vào CSV. Rubric: docs/rubric-bang-chung-du.md


## s_bf9ae3a9884e1845 — H02

**Câu hỏi:** How does LoginRateLimiter.record_failure decide to block an IP address?

**Ý gold (1):**

1. Under an advisory lock it increments failure_count within login_window_seconds (resetting to 1 when the window expired) and sets blocked_until = now + login_lock_seconds once failure_count >= login_max_failures.

**Ngữ cảnh:**

````text
# src/gps_density/auth/rate_limit.py L89-117
    def record_failure(self, identity_hash: str, *, now: datetime) -> None:
        with self._session_factory.begin() as session:
            self._lock_identity(session, identity_hash)
            bucket = session.get(AuthLoginRateLimit, identity_hash)
            if bucket is None:
                bucket = AuthLoginRateLimit(
                    identity_hash=identity_hash,
                    window_started_at=now,
                    failure_count=0,
                    blocked_until=None,
                    updated_at=now,
                )
                session.add(bucket)

            window_expired = now >= bucket.window_started_at + timedelta(
                seconds=self._settings.login_window_seconds
            )
            if window_expired:
                bucket.window_started_at = now
                bucket.failure_count = 1
                bucket.blocked_until = None
            else:
                bucket.failure_count += 1

            if bucket.failure_count >= self._settings.login_max_failures:
                bucket.blocked_until = now + timedelta(
                    seconds=self._settings.login_lock_seconds
                )
            bucket.updated_at = now

---

# src/gps_density/auth/rate_limit.py L13-92
class LoginRateLimiter:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        settings: AuthSettings,
    ) -> None:
        self._session_factory = session_factory
        self._settings = settings

    def identity_hash(self, ip_address: str | None) -> str:
        identity = ip_address.strip() if ip_address else "unknown"
        return hash_token(f"login-ip:{identity}", self._settings.token_pepper)

    def consume(
        self,
        scope: str,
        identity: str | None,
        *,
        now: datetime,
        limit: int,
        window_seconds: int,
    ) -> bool:
        if limit <= 0 or window_seconds <= 0:
            raise ValueError("Rate limit and window must be greater than zero")
        normalized_identity = identity.strip() if identity else "unknown"
        identity_hash = hash_token(
            f"{scope}:{normalized_identity}",
            self._settings.token_pepper,
        )
        with self._session_factory.begin() as session:
            self._lock_identity(session, identity_hash)
            bucket = session.scalar(
                select(AuthLoginRateLimit)
                .where(AuthLoginRateLimit.identity_hash == identity_hash)
                .with_for_update()
            )
            if bucket is None:
                session.add(
                    AuthLoginRateLimit(
                        identity_hash=identity_hash,
                        window_started_at=now,
                        failure_count=1,
                        blocked_until=None,
                        updated_at=now,
                    )
                )
                return True
            if now >= bucket.window_started_at + timedelta(seconds=window_seconds):
                bucket.window_started_at = now
                bucket.failure_count = 1
                bucket.blocked_until = None
                bucket.updated_at = now
                return True
            if bucket.failure_count >= limit:
                return False
            bucket.failure_count += 1
            bucket.updated_at = now
            return True

    def is_blocked(self, identity_hash: str, *, now: datetime) -> bool:
        with self._session_factory.begin() as session:
            bucket = session.scalar(
                select(AuthLoginRateLimit)
                .where(AuthLoginRateLimit.identity_hash == identity_hash)
                .with_for_update()
            )
            if bucket is None or bucket.blocked_until is None:
                return False
            if bucket.blocked_until > now:
                return True
            bucket.failure_count = 0
            bucket.window_started_at = now
            bucket.blocked_until = None
            bucket.updated_at = now
            return False

    def record_failure(self, identity_hash: str, *, now: datetime) -> None:
        with self._session_factory.begin() as session:
            self._lock_identity(session, identity_hash)
            bucket = session.get(AuthLoginRateLimit, identity_hash)

---

# src/gps_density/auth/models.py L108-123
class AuthLoginRateLimit(Base):
    __tablename__ = "auth_login_rate_limits"
    __table_args__ = (
        CheckConstraint(
            "failure_count >= 0", name="ck_auth_login_rate_limits_failure_count"
        ),
        Index("ix_auth_login_rate_limits_updated_at", "updated_at"),
    )

    identity_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    window_started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    failure_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    blocked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

---

# src/gps_density/auth/repository.py L58-86
    def record_login_failure(
        self,
        user_id: UUID,
        *,
        now: datetime,
        window_seconds: int,
        max_failures: int,
        lock_seconds: int,
    ) -> None:
        with self._session_factory.begin() as session:
            user = session.scalar(
                select(User).where(User.id == user_id).with_for_update()
            )
            if user is None or user.status is not UserStatus.ACTIVE:
                return

            window_started = user.failed_login_window_started_at
            if (
                window_started is None
                or now >= window_started + timedelta(seconds=window_seconds)
            ):
                user.failed_login_count = 1
                user.failed_login_window_started_at = now
            else:
                user.failed_login_count += 1

            if user.failed_login_count >= max_failures:
                user.locked_until = now + timedelta(seconds=lock_seconds)
            user.updated_at = now

---

# src/gps_density/auth/rate_limit.py L119-127
    def record_success(self, identity_hash: str, *, now: datetime) -> None:
        retention_cutoff = now - timedelta(hours=24)
        with self._session_factory.begin() as session:
            session.execute(
                delete(AuthLoginRateLimit).where(
                    (AuthLoginRateLimit.identity_hash == identity_hash)
                    | (AuthLoginRateLimit.updated_at < retention_cutoff)
                )
            )

---

# src/gps_density/auth/router.py L236-258
def _login_with_rate_limit(request: Request, payload: LoginRequest) -> TokenPair:
    client = _client_context(request)
    limiter = request.app.state.login_rate_limiter
    identity_hash = limiter.identity_hash(client.ip_address)
    now = datetime.now(timezone.utc)
    if limiter.is_blocked(identity_hash, now=now):
        raise ApiError(
            429,
            "AUTH_RATE_LIMITED",
            "Có quá nhiều lần đăng nhập thất bại. Vui lòng thử lại sau.",
        )
    try:
        pair = _auth_service(request).login(
            payload.email,
            payload.password,
            client=client,
        )
    except AuthFailure as error:
        if error.code == "AUTH_INVALID_CREDENTIALS":
            limiter.record_failure(identity_hash, now=now)
        raise ApiError(error.status_code, error.code, error.message) from None
    limiter.record_success(identity_hash, now=now)
    return pair

---

# src/gps_density/auth/repository.py L48-127
class AuthRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def find_user_for_login(self, normalized_email: str) -> User | None:
        with self._session_factory() as session:
            return session.scalar(
                select(User).where(User.normalized_email == normalized_email)
            )

    def record_login_failure(
        self,
        user_id: UUID,
        *,
        now: datetime,
        window_seconds: int,
        max_failures: int,
        lock_seconds: int,
    ) -> None:
        with self._session_factory.begin() as session:
            user = session.scalar(
                select(User).where(User.id == user_id).with_for_update()
            )
            if user is None or user.status is not UserStatus.ACTIVE:
                return

            window_started = user.failed_login_window_started_at
            if (
                window_started is None
                or now >= window_started + timedelta(seconds=window_seconds)
            ):
                user.failed_login_count = 1
                user.failed_login_window_started_at = now
            else:
                user.failed_login_count += 1

            if user.failed_login_count >= max_failures:
                user.locked_until = now + timedelta(seconds=lock_seconds)
            user.updated_at = now

    def create_session(
        self,
        user_id: UUID,
        *,
        access_token_hash: str,
        refresh_token_hash: str,
        now: datetime,
        access_ttl_seconds: int,
        refresh_idle_ttl_seconds: int,
        session_absolute_ttl_seconds: int,
        ip_address: str | None,
        user_agent: str | None,
    ) -> SessionRecord | None:
        result: SessionRecord | None = None
        with self._session_factory.begin() as session:
            user = session.scalar(
                select(User).where(User.id == user_id).with_for_update()
            )
            if (
                user is None
                or user.status is not UserStatus.ACTIVE
                or (user.locked_until is not None and user.locked_until > now)
            ):
                return None

            absolute_expires_at = now + timedelta(
                seconds=session_absolute_ttl_seconds
            )
            refresh_expires_at = min(
                now + timedelta(seconds=refresh_idle_ttl_seconds),
                absolute_expires_at,
            )
            access_expires_at = min(
                now + timedelta(seconds=access_ttl_seconds),
                refresh_expires_at,
            )
            auth_session = AuthSession(
                id=uuid4(),
                user_id=user.id,
                family_id=uuid4(),

---

# src/gps_density/map_api/builder.py L43-43
    def requeue_failed(self, from_date: date, to_date: date) -> int: ...

---

# src/gps_density/accounts/repository.py L94-95
class AccountFailure(AccountDomainError):
    """Raised for a public account action that must not leak internal state."""

---

# src/gps_density/map_api/build_repository.py L188-205
    def requeue_failed(self, from_date: date, to_date: date) -> int:
        statement = (
            update(MapDailyBuild)
            .where(
                MapDailyBuild.status == MapBuildStatus.FAILED,
                MapDailyBuild.gps_date.between(from_date, to_date),
            )
            .values(
                status=MapBuildStatus.PENDING,
                last_error=None,
                lease_expires_at=None,
                finished_at=None,
                updated_at=datetime.now(timezone.utc),
            )
            .returning(MapDailyBuild.id)
        )
        with self._session_factory.begin() as session:
            return len(session.scalars(statement).all())

---

# src/gps_density/mail/service.py L171-182
    def _mark_failed(
        self,
        claim: EmailOutboxRecord,
        error_code: str,
    ) -> None:
        self._repository.mark_failed(
            claim.id,
            worker_id=self._worker_id,
            now=self._now(),
            error_code=error_code,
            error_message=_safe_error_message(error_code),
        )
````


## s_e7782e1626faff4c — I08

**Câu hỏi:** Which code is affected if renew_reconciliation_lease starts raising an exception instead of returning False when the lease is lost?

**Ý gold (2):**

1. OperationsRepository.renew_reconciliation_lease and its only direct caller _LeaseKeeper._run, which already turns a False result into ReconciliationLeaseLostError inside a catch-all that stores the error and stops the keeper
2. a raised exception would follow the same path.

**Ngữ cảnh:**

````text
# src/gps_density/operations/backfill_worker.py L29-30
class ReconciliationLeaseLostError(RuntimeError):
    """Raised when a worker can no longer prove ownership of a job."""

---

# src/gps_density/operations/backfill_worker.py L66-70
    def raise_if_failed(self) -> None:
        with self._error_lock:
            error = self._error
        if error is not None:
            raise ReconciliationLeaseLostError(str(error)) from error

---

# src/gps_density/operations/repository.py L1075-1098
    def renew_reconciliation_lease(
        self,
        job_id: int,
        worker_instance_id: str,
        now: datetime,
        *,
        lease_seconds: int,
    ) -> bool:
        if lease_seconds <= 0:
            raise ValueError("lease_seconds must be greater than zero")
        with self._session_factory.begin() as session:
            result = session.execute(
                update(BackfillJob)
                .where(
                    BackfillJob.id == job_id,
                    BackfillJob.status == JobStatus.RUNNING,
                    BackfillJob.worker_instance_id == worker_instance_id,
                )
                .values(
                    lease_expires_at=now + timedelta(seconds=lease_seconds),
                    updated_at=now,
                )
            )
            return int(result.rowcount or 0) == 1

---

# src/gps_density/operations/repository.py L1267-1343
    def recover_expired_reconciliation_leases(
        self,
        now: datetime,
        *,
        max_attempts: int = RECONCILIATION_MAX_ATTEMPTS,
    ) -> int:
        if max_attempts <= 0:
            raise ValueError("max_attempts must be greater than zero")
        with self._session_factory.begin() as session:
            rows = session.execute(
                select(BackfillJob, BackfillRun)
                .join(BackfillRun, BackfillRun.id == BackfillJob.run_id)
                .where(
                    BackfillJob.status == JobStatus.RUNNING,
                    BackfillJob.lease_expires_at <= now,
                    BackfillRun.status.in_(
                        (RunStatus.RUNNING, RunStatus.CANCELLING)
                    ),
                    BackfillRun.trigger_source.in_(BACKGROUND_TRIGGER_SOURCES),
                )
                .order_by(BackfillJob.id)
                .with_for_update(skip_locked=True, of=BackfillJob)
            ).all()
            cancelling_run_ids: set[int] = set()
            failed_run_ids: set[int] = set()
            locked_run_ids: set[int] = set()
            for job, run in rows:
                worker_instance_id = job.worker_instance_id
                cancelling = run.status is RunStatus.CANCELLING
                exhausted = not cancelling and job.attempts_in_run >= max_attempts
                if cancelling:
                    job.status = JobStatus.CANCELLED
                    job.last_error = None
                elif exhausted:
                    job.status = JobStatus.FAILED
                    job.last_error = (
                        f"Background lease expired after {max_attempts} attempts"
                    )
                else:
                    job.status = JobStatus.RETRY
                    job.last_error = "Background lease expired"
                job.next_retry_at = now if job.status is JobStatus.RETRY else None
                job.lease_expires_at = None
                job.worker_instance_id = None
                job.finished_at = now if cancelling or exhausted else None
                job.updated_at = now
                if cancelling:
                    cancelling_run_ids.add(run.id)
                elif exhausted:
                    if run.id not in locked_run_ids:
                        session.get(
                            BackfillRun,
                            run.id,
                            with_for_update=True,
                            populate_existing=True,
                        )
                        locked_run_ids.add(run.id)
                    run.failed_job_count += 1
                    if run.last_error is None:
                        run.last_error = job.last_error
                    failed_run_ids.add(run.id)
                if worker_instance_id is not None:
                    self._clear_worker_job(
                        session,
                        worker_instance_id,
                        job.id,
                        job.vehicle_id,
                        now,
                        processed=False,
                    )
            for run_id in cancelling_run_ids | failed_run_ids:
                self._finalize_reconciliation_run_if_terminal(
                    session,
                    run_id,
                    now,
                )
            return len(rows)

---

# src/gps_density/operations/live_worker.py L29-30
class LiveLeaseLostError(RuntimeError):
    """Raised when a worker can no longer prove ownership of its live claim."""

---

# src/gps_density/operations/map_worker.py L80-81
class MapRefreshLeaseLostError(RuntimeError):
    """Raised when a map worker can no longer prove queue ownership."""

---

# src/gps_density/operations/backfill_worker.py L72-89
    def _run(self) -> None:
        while not self._stop_event.wait(self._refresh_seconds):
            try:
                renewed = self._repository.renew_reconciliation_lease(
                    self._job_id,
                    self._worker_instance_id,
                    self._now(),
                    lease_seconds=self._lease_seconds,
                )
                if not renewed:
                    raise ReconciliationLeaseLostError(
                        f"Reconciliation lease ownership lost for job {self._job_id}"
                    )
            except BaseException as error:
                with self._error_lock:
                    self._error = error
                self._stop_event.set()
                return

---

# src/gps_density/operations/backfill_worker.py L33-89
class _LeaseKeeper:
    def __init__(
        self,
        repository: OperationsRepository,
        *,
        job_id: int,
        worker_instance_id: str,
        lease_seconds: int,
        refresh_seconds: float,
        now: Callable[[], datetime],
    ) -> None:
        self._repository = repository
        self._job_id = job_id
        self._worker_instance_id = worker_instance_id
        self._lease_seconds = lease_seconds
        self._refresh_seconds = refresh_seconds
        self._now = now
        self._stop_event = Event()
        self._error_lock = Lock()
        self._error: BaseException | None = None
        self._thread = Thread(
            target=self._run,
            name=f"{worker_instance_id}-backfill-lease-{job_id}",
            daemon=True,
        )

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        self._thread.join()

    def raise_if_failed(self) -> None:
        with self._error_lock:
            error = self._error
        if error is not None:
            raise ReconciliationLeaseLostError(str(error)) from error

    def _run(self) -> None:
        while not self._stop_event.wait(self._refresh_seconds):
            try:
                renewed = self._repository.renew_reconciliation_lease(
                    self._job_id,
                    self._worker_instance_id,
                    self._now(),
                    lease_seconds=self._lease_seconds,
                )
                if not renewed:
                    raise ReconciliationLeaseLostError(
                        f"Reconciliation lease ownership lost for job {self._job_id}"
                    )
            except BaseException as error:
                with self._error_lock:
                    self._error = error
                self._stop_event.set()
                return

---

# src/gps_density/operations/live_worker.py L71-75
    def raise_if_failed(self) -> None:
        with self._error_lock:
            error = self._error
        if error is not None:
            raise LiveLeaseLostError(str(error)) from error

---

# src/gps_density/operations/repository.py L1589-1623
    def recover_expired_live_leases(self, now: datetime) -> int:
        with self._session_factory.begin() as session:
            rows = session.execute(
                select(VehicleSyncState, Vehicle.is_active)
                .join(Vehicle, Vehicle.id == VehicleSyncState.vehicle_id)
                .where(
                    VehicleSyncState.status == VehicleSyncStatus.RUNNING,
                    VehicleSyncState.lease_expires_at <= now,
                )
                .order_by(VehicleSyncState.vehicle_id)
                .with_for_update(skip_locked=True, of=VehicleSyncState)
            ).all()
            for state, vehicle_active in rows:
                worker_instance_id = state.worker_instance_id
                state.status = (
                    VehicleSyncStatus.RETRY
                    if vehicle_active
                    else VehicleSyncStatus.PAUSED
                )
                state.consecutive_error_count += 1
                state.next_retry_at = now if vehicle_active else None
                state.last_error = "Live lease expired"
                state.lease_expires_at = None
                state.worker_instance_id = None
                state.revision += 1
                state.updated_at = now
                if worker_instance_id is not None:
                    self._clear_worker_vehicle(
                        session,
                        worker_instance_id,
                        state.vehicle_id,
                        now,
                        processed=False,
                    )
            return len(rows)

---

# src/gps_density/operations/repository.py L1527-1550
    def renew_live_lease(
        self,
        vehicle_id: int,
        worker_instance_id: str,
        now: datetime,
        *,
        lease_seconds: int,
    ) -> bool:
        if lease_seconds <= 0:
            raise ValueError("lease_seconds must be greater than zero")
        with self._session_factory.begin() as session:
            result = session.execute(
                update(VehicleSyncState)
                .where(
                    VehicleSyncState.vehicle_id == vehicle_id,
                    VehicleSyncState.status == VehicleSyncStatus.RUNNING,
                    VehicleSyncState.worker_instance_id == worker_instance_id,
                )
                .values(
                    lease_expires_at=now + timedelta(seconds=lease_seconds),
                    updated_at=now,
                )
            )
            return int(result.rowcount or 0) == 1

---

# src/gps_density/operations/map_worker.py L117-121
    def raise_if_failed(self) -> None:
        with self._error_lock:
            error = self._error
        if error is not None:
            raise MapRefreshLeaseLostError(str(error)) from error

---

# src/gps_density/operations/repository.py L1898-1921
    def renew_map_refresh_lease(
        self,
        queue_id: int,
        worker_instance_id: str,
        now: datetime,
        *,
        lease_seconds: int,
    ) -> bool:
        if lease_seconds <= 0:
            raise ValueError("lease_seconds must be greater than zero")
        with self._session_factory.begin() as session:
            result = session.execute(
                update(MapRefreshQueue)
                .where(
                    MapRefreshQueue.id == queue_id,
                    MapRefreshQueue.status == MapRefreshStatus.RUNNING,
                    MapRefreshQueue.worker_instance_id == worker_instance_id,
                )
                .values(
                    lease_expires_at=now + timedelta(seconds=lease_seconds),
                    updated_at=now,
                )
            )
            return int(result.rowcount or 0) == 1
````


## s_a8b506f84fab8238 — L17

**Câu hỏi:** Where does the frontend decide whether a user can see a given navigation item, based on 'all' versus 'any' permission matching?

**Ý gold (1):**

1. web/src/app/navigation.ts canAccessNavigationItem: maps the item's required permissions through hasPermission, then uses every() for permissionMode 'all' or some() for 'any'.

**Ngữ cảnh:**

````text
# web/src/app/navigation.ts L48-56
export function canAccessNavigationItem(
  item: NavigationItem,
  hasPermission: (key: string) => boolean,
): boolean {
  const checks = item.permissions.map(hasPermission);
  return item.permissionMode === "all"
    ? checks.every(Boolean)
    : checks.some(Boolean);
}

---

# web/src/app/app.tsx L103-119
function FirstPermittedRoute() {
  const auth = useAuth();
  const firstItem = NAVIGATION_ITEMS.find((item) =>
    canAccessNavigationItem(item, auth.hasPermission),
  );

  if (firstItem) {
    return <Navigate to={firstItem.path} replace />;
  }

  return (
    <main className="access-denied">
      <h1>Chưa có chức năng được cấp quyền</h1>
      <p>Vui lòng liên hệ quản trị viên để kiểm tra quyền của tài khoản.</p>
    </main>
  );
}

---

# web/src/app/protected-route.tsx L12-44
export function ProtectedRoute({ children, permission }: ProtectedRouteProps) {
  const auth = useAuth();
  const location = useLocation();

  if (auth.status === "loading") {
    return <AppStatus message="Đang kiểm tra phiên đăng nhập..." />;
  }

  if (auth.status === "error") {
    return (
      <AppStatus
        message="Không thể kiểm tra phiên đăng nhập."
        onRetry={() => void auth.retry()}
      />
    );
  }

  if (auth.status === "anonymous") {
    const returnTo = `${location.pathname}${location.search}`;
    return <Navigate to={`/login?returnTo=${encodeURIComponent(returnTo)}`} replace />;
  }

  if (permission && !auth.hasPermission(permission)) {
    return (
      <main className="access-denied">
        <h1>Không có quyền truy cập</h1>
        <p>Tài khoản của bạn chưa được cấp quyền sử dụng chức năng này.</p>
      </main>
    );
  }

  return children;
}

---

# web/src/app/navigation.ts L4-47
export type NavigationItem = {
  key: string;
  title: string;
  path: string;
  permissions: readonly string[];
  permissionMode: "all" | "any";
  icon: LucideIcon;
};

export const NAVIGATION_ITEMS: readonly NavigationItem[] = [
  {
    key: "dashboard",
    title: "Dashboard",
    path: "/dashboard",
    permissions: ["dashboard.view"],
    permissionMode: "all",
    icon: LayoutDashboard,
  },
  {
    key: "operations",
    title: "Vận hành",
    path: "/operations",
    permissions: ["operations.view"],
    permissionMode: "all",
    icon: Activity,
  },
  {
    key: "map",
    title: "Bản đồ",
    path: "/map",
    permissions: ["map.view"],
    permissionMode: "all",
    icon: Map,
  },
  {
    key: "admin",
    title: "Quản trị",
    path: "/admin",
    permissions: ["accounts.view", "roles.view"],
    permissionMode: "any",
    icon: ShieldCheck,
  },
];


---

# web/src/features/admin/admin-types.ts L83-87
export type PermissionListResponse = {
  items: Permission[];
  total: number;
};


---

# web/src/app/protected-route.tsx L7-11
type ProtectedRouteProps = {
  children: ReactNode;
  permission?: string;
};


---

# web/src/features/admin/roles/permission-picker.tsx L12-17
type PermissionGroup = {
  module: string;
  permissions: Permission[];
  sortOrder: number;
};


---

# src/gps_density/roles/repository.py L37-42
class PermissionView:
    key: str
    title_vi: str
    description_vi: str
    module: str
    sort_order: int

---

# src/gps_density/accounts/router.py L300-306
def _require_dynamic_permission(principal: Principal, permission_key: str) -> None:
    if permission_key not in principal.permission_keys:
        raise ApiError(
            403,
            "PERMISSION_DENIED",
            "Bạn không có quyền thực hiện chức năng này.",
        )

---

# src/gps_density/roles/repository.py L440-447
    def _permission_view(permission: Permission) -> PermissionView:
        return PermissionView(
            key=permission.key,
            title_vi=permission.title_vi,
            description_vi=permission.description_vi,
            module=permission.module,
            sort_order=permission.sort_order,
        )

---

# src/gps_density/api/dependencies.py L28-37
    def dependency(
        principal: Annotated[Principal, Depends(current_principal)],
    ) -> Principal:
        if permission_key not in principal.permission_keys:
            raise ApiError(
                403,
                "PERMISSION_DENIED",
                "Bạn không có quyền thực hiện chức năng này.",
            )
        return principal

---

# src/gps_density/roles/schemas.py L17-19
class PermissionListResponse(BaseModel):
    items: tuple[PermissionResponse, ...]
    total: int

---

# web/src/features/admin/admin-types.ts L75-82
export type Permission = {
  key: string;
  title_vi: string;
  description_vi: string;
  module: string;
  sort_order: number;
};


---

# src/gps_density/roles/router.py L129-147
    def list_permissions(
        principal: Annotated[
            Principal, Depends(require_permission("roles.view"))
        ],
    ) -> PermissionListResponse:
        permissions = role_service.list_permissions()
        return PermissionListResponse(
            items=tuple(
                PermissionResponse(
                    key=item.key,
                    title_vi=item.title_vi,
                    description_vi=item.description_vi,
                    module=item.module,
                    sort_order=item.sort_order,
                )
                for item in permissions
            ),
            total=len(permissions),
        )

---

# src/gps_density/api/dependencies.py L50-59
    def dependency(
        principal: Annotated[Principal, Depends(current_principal)],
    ) -> Principal:
        if not set(required_keys).intersection(principal.permission_keys):
            raise ApiError(
                403,
                "PERMISSION_DENIED",
                "Bạn không có quyền thực hiện chức năng này.",
            )
        return principal

---

# src/gps_density/api/dependencies.py L24-39
def require_permission(permission_key: str):
    if permission_key not in permission_keys():
        raise ValueError(f"Unknown permission key: {permission_key}")

    def dependency(
        principal: Annotated[Principal, Depends(current_principal)],
    ) -> Principal:
        if permission_key not in principal.permission_keys:
            raise ApiError(
                403,
                "PERMISSION_DENIED",
                "Bạn không có quyền thực hiện chức năng này.",
            )
        return principal

    return dependency

---

# web/src/features/admin/admin-page.tsx L37-47
export function AdminIndexRedirect() {
  const auth = useAuth();

  if (auth.hasPermission("accounts.view")) {
    return <Navigate to="/admin/accounts" replace />;
  }
  if (auth.hasPermission("roles.view")) {
    return <Navigate to="/admin/roles" replace />;
  }
  return <Navigate to="/" replace />;
}

---

# web/src/features/admin/roles/permission-picker.tsx L52-131
export function PermissionPicker({
  permissions,
  selectedKeys,
  disabled = false,
  onChange,
}: PermissionPickerProps) {
  const sortedPermissions = useMemo(
    () => [...permissions].sort((left, right) =>
      left.sort_order - right.sort_order || left.key.localeCompare(right.key)),
    [permissions],
  );
  const groups = useMemo<PermissionGroup[]>(() => {
    const grouped = new Map<string, Permission[]>();
    sortedPermissions.forEach((permission) => {
      const current = grouped.get(permission.module) ?? [];
      current.push(permission);
      grouped.set(permission.module, current);
    });
    return Array.from(grouped, ([module, items]) => ({
      module,
      permissions: items,
      sortOrder: Math.min(...items.map((item) => item.sort_order)),
    })).sort((left, right) =>
      left.sortOrder - right.sortOrder || left.module.localeCompare(right.module, "vi"));
  }, [sortedPermissions]);
  const selected = new Set(selectedKeys);

  const emit = (nextSelected: Set<string>) => {
    onChange(
      sortedPermissions
        .map((permission) => permission.key)
        .filter((key) => nextSelected.has(key)),
    );
  };

  return (
    <div className="permission-picker">
      {groups.map((group) => {
        const selectedCount = group.permissions.filter((permission) => selected.has(permission.key)).length;
        const allSelected = selectedCount === group.permissions.length;
        return (
          <fieldset
            key={group.module}
            className="permission-group permission-module"
            aria-label={group.module}
          >
            <legend>
              <ModuleCheckbox
                module={group.module}
                checked={allSelected}
                indeterminate={selectedCount > 0 && !allSelected}
                disabled={disabled}
                onChange={() => {
                  const next = new Set(selected);
                  group.permissions.forEach((permission) => {
                    if (allSelected) {
                      next.delete(permission.key);
                    } else {
                      next.add(permission.key);
                    }
                  });
                  emit(next);
                }}
              />
              <span>{group.module}</span>
            </legend>
            <div className="permission-list">
              {group.permissions.map((permission) => (
                <label key={permission.key} className="permission-option">
                  <input
                    type="checkbox"
                    aria-label={permission.title_vi}
                    checked={selected.has(permission.key)}
                    disabled={disabled}
                    onChange={() => {
                      const next = new Set(selected);
                      if (next.has(permission.key)) {
                        next.delete(permission.key);
                      } else {
                        next.add(permission.key);

---

# src/gps_density/roles/schemas.py L9-14
class PermissionResponse(BaseModel):
    key: str
    title_vi: str
    description_vi: str
    module: str
    sort_order: int

---

# web/src/features/auth/login-page.tsx L154-166
function getSafeReturnTo(search: string): string {
  const candidate = new URLSearchParams(search).get("returnTo");
  if (
    !candidate ||
    !candidate.startsWith("/") ||
    candidate.startsWith("//") ||
    candidate.startsWith("/login") ||
    candidate.startsWith("/activate")
  ) {
    return "/";
  }
  return candidate;
}

---

# src/gps_density/api/dependencies.py L42-61
def require_any_permission(*required_keys: str):
    if not required_keys:
        raise ValueError("At least one permission key is required")
    known_keys = set(permission_keys())
    for permission_key in required_keys:
        if permission_key not in known_keys:
            raise ValueError(f"Unknown permission key: {permission_key}")

    def dependency(
        principal: Annotated[Principal, Depends(current_principal)],
    ) -> Principal:
        if not set(required_keys).intersection(principal.permission_keys):
            raise ApiError(
                403,
                "PERMISSION_DENIED",
                "Bạn không có quyền thực hiện chức năng này.",
            )
        return principal

    return dependency

---

# src/gps_density/iam/repository.py L26-31
class ReadinessPermission:
    key: str
    title_vi: str
    description_vi: str
    module: str
    sort_order: int

---

# src/gps_density/roles/repository.py L59-60
class RoleDetail(RoleSummary):
    permissions: tuple[PermissionView, ...]

---

# src/gps_density/iam/permissions.py L5-10
class PermissionDefinition:
    key: str
    title_vi: str
    description_vi: str
    module: str
    sort_order: int

---

# web/src/features/admin/roles/permission-picker.tsx L5-11
type PermissionPickerProps = {
  permissions: Permission[];
  selectedKeys: readonly string[];
  disabled?: boolean;
  onChange: (keys: string[]) => void;
};


---

# src/gps_density/iam/permissions.py L192-193
def permission_keys() -> tuple[str, ...]:
    return tuple(item.key for item in PERMISSIONS)
````


## s_ea238e0084d25942 — L17

**Câu hỏi:** Where does the frontend decide whether a user can see a given navigation item, based on 'all' versus 'any' permission matching?

**Ý gold (1):**

1. web/src/app/navigation.ts canAccessNavigationItem: maps the item's required permissions through hasPermission, then uses every() for permissionMode 'all' or some() for 'any'.

**Ngữ cảnh:**

````text
# web/src/app/navigation.ts L48-56
export function canAccessNavigationItem(
  item: NavigationItem,
  hasPermission: (key: string) => boolean,
): boolean {
  const checks = item.permissions.map(hasPermission);
  return item.permissionMode === "all"
    ? checks.every(Boolean)
    : checks.some(Boolean);
}

---

# web/src/app/app.tsx L103-119
function FirstPermittedRoute() {
  const auth = useAuth();
  const firstItem = NAVIGATION_ITEMS.find((item) =>
    canAccessNavigationItem(item, auth.hasPermission),
  );

  if (firstItem) {
    return <Navigate to={firstItem.path} replace />;
  }

  return (
    <main className="access-denied">
      <h1>Chưa có chức năng được cấp quyền</h1>
      <p>Vui lòng liên hệ quản trị viên để kiểm tra quyền của tài khoản.</p>
    </main>
  );
}

---

# web/src/app/protected-route.tsx L12-44
export function ProtectedRoute({ children, permission }: ProtectedRouteProps) {
  const auth = useAuth();
  const location = useLocation();

  if (auth.status === "loading") {
    return <AppStatus message="Đang kiểm tra phiên đăng nhập..." />;
  }

  if (auth.status === "error") {
    return (
      <AppStatus
        message="Không thể kiểm tra phiên đăng nhập."
        onRetry={() => void auth.retry()}
      />
    );
  }

  if (auth.status === "anonymous") {
    const returnTo = `${location.pathname}${location.search}`;
    return <Navigate to={`/login?returnTo=${encodeURIComponent(returnTo)}`} replace />;
  }

  if (permission && !auth.hasPermission(permission)) {
    return (
      <main className="access-denied">
        <h1>Không có quyền truy cập</h1>
        <p>Tài khoản của bạn chưa được cấp quyền sử dụng chức năng này.</p>
      </main>
    );
  }

  return children;
}

---

# web/src/app/navigation.ts L4-47
export type NavigationItem = {
  key: string;
  title: string;
  path: string;
  permissions: readonly string[];
  permissionMode: "all" | "any";
  icon: LucideIcon;
};

export const NAVIGATION_ITEMS: readonly NavigationItem[] = [
  {
    key: "dashboard",
    title: "Dashboard",
    path: "/dashboard",
    permissions: ["dashboard.view"],
    permissionMode: "all",
    icon: LayoutDashboard,
  },
  {
    key: "operations",
    title: "Vận hành",
    path: "/operations",
    permissions: ["operations.view"],
    permissionMode: "all",
    icon: Activity,
  },
  {
    key: "map",
    title: "Bản đồ",
    path: "/map",
    permissions: ["map.view"],
    permissionMode: "all",
    icon: Map,
  },
  {
    key: "admin",
    title: "Quản trị",
    path: "/admin",
    permissions: ["accounts.view", "roles.view"],
    permissionMode: "any",
    icon: ShieldCheck,
  },
];


---

# web/src/features/admin/admin-types.ts L83-87
export type PermissionListResponse = {
  items: Permission[];
  total: number;
};


---

# web/src/app/app-shell.tsx L16-42
export function AppShell() {
  const auth = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(location.pathname === "/map");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);
  const [logoutError, setLogoutError] = useState<string | null>(null);

  const items = useMemo(
    () => NAVIGATION_ITEMS.filter((item) => canAccessNavigationItem(item, auth.hasPermission)),
    [auth],
  );
  const activeItem = items.find((item) => location.pathname.startsWith(item.path));

  useEffect(() => {
    if (location.pathname === "/map") {
      setCollapsed(true);
    }
    setMobileOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    if (!mobileOpen) {
      return;
    }


---

# web/src/app/app.tsx L19-98
export function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/activate" element={<ActivationPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <FirstPermittedRoute />
          </ProtectedRoute>
        }
      />
      <Route
        element={
          <ProtectedRoute>
            <AppShell />
          </ProtectedRoute>
        }
      >
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute permission="dashboard.view">
              <DashboardPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/operations"
          element={
            <ProtectedRoute permission="operations.view">
              <OperationsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/operations/runs/:runId"
          element={
            <ProtectedRoute permission="operations.view">
              <RunDetailPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/map"
          element={
            <ProtectedRoute permission="map.view">
              <MapPage />
            </ProtectedRoute>
          }
        />
        <Route path="/admin" element={<AdminPage />}>
          <Route index element={<AdminIndexRedirect />} />
          <Route
            path="accounts"
            element={
              <ProtectedRoute permission="accounts.view">
                <AccountsTab />
              </ProtectedRoute>
            }
          />
          <Route
            path="roles"
            element={
              <ProtectedRoute permission="roles.view">
                <RolesTab />
              </ProtectedRoute>
            }
          />
        </Route>
      </Route>
      <Route
        path="*"
        element={
          <ProtectedRoute>
            <FirstPermittedRoute />
          </ProtectedRoute>
        }
      />

---

# web/src/features/auth/auth-context.tsx L93-99
export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (!value) {
    throw new Error("useAuth phải được dùng bên trong AuthProvider");
  }
  return value;
}

---

# web/src/features/admin/admin-page.tsx L37-47
export function AdminIndexRedirect() {
  const auth = useAuth();

  if (auth.hasPermission("accounts.view")) {
    return <Navigate to="/admin/accounts" replace />;
  }
  if (auth.hasPermission("roles.view")) {
    return <Navigate to="/admin/roles" replace />;
  }
  return <Navigate to="/" replace />;
}

---

# web/src/components/app-status.tsx L6-17
export function AppStatus({ message, onRetry }: AppStatusProps) {
  return (
    <div className="app-status" role="status" aria-live="polite">
      <p>{message}</p>
      {onRetry ? (
        <button type="button" onClick={onRetry}>
          Thử lại
        </button>
      ) : null}
    </div>
  );
}

---

# web/src/features/admin/admin-page.tsx L11-36
export function AdminPage() {
  const auth = useAuth();
  const location = useLocation();
  const activeTitle = location.pathname.startsWith("/admin/roles")
    ? "Quản trị vai trò"
    : "Quản trị tài khoản";

  return (
    <section className="admin-page" aria-labelledby="admin-page-title">
      <header className="admin-page-header">
        <h1 id="admin-page-title">{activeTitle}</h1>
        <nav className="admin-tabs" aria-label="Chức năng quản trị">
          {ADMIN_TABS.filter((tab) => auth.hasPermission(tab.permission)).map((tab) => (
            <NavLink key={tab.key} to={tab.path}>
              {tab.title}
            </NavLink>
          ))}
        </nav>
      </header>
      <div className="admin-tab-content">
        <Outlet />
      </div>
    </section>
  );
}


---

# web/src/app/live-updates.tsx L25-104
export function LiveUpdatesProvider({ children }: { children: ReactNode }) {
  const auth = useAuth();
  const userId = auth.user?.id;
  const canViewMap = auth.hasPermission("map.view");
  const canViewOperations = auth.hasPermission("operations.view");
  const permissionSignature = auth.user?.permissions.slice().sort().join("|") ?? "";
  const retryAuth = useRef(auth.retry);
  retryAuth.current = auth.retry;
  const [state, setState] = useState<LiveUpdates>({ ...OFFLINE, status: "connecting" });

  useEffect(() => {
    if (!userId || (!canViewMap && !canViewOperations)) {
      return;
    }

    let disposed = false;
    let source: EventSource | null = null;
    let timer: ReturnType<typeof setTimeout> | null = null;
    let failures = 0;

    const close = () => {
      source?.close();
      source = null;
      if (timer !== null) {
        clearTimeout(timer);
        timer = null;
      }
    };

    const connect = () => {
      if (disposed || document.visibilityState === "hidden") return;
      source = new EventSource(buildApiUrl("/api/v1/live/stream"), {
        withCredentials: true,
      });
      const current = source;
      current.addEventListener("ready", () => {
        if (source !== current || disposed) return;
        failures = 0;
        setState((previous) => ({
          status: "live",
          vehiclesRevision: previous.vehiclesRevision + Number(canViewMap),
          operationsRevision: previous.operationsRevision + Number(canViewOperations),
        }));
      });
      current.addEventListener("vehicles_changed", () => {
        if (source === current && canViewMap) {
          setState((previous) => ({
            ...previous,
            vehiclesRevision: previous.vehiclesRevision + 1,
          }));
        }
      });
      current.addEventListener("operations_changed", () => {
        if (source === current && canViewOperations) {
          setState((previous) => ({
            ...previous,
            operationsRevision: previous.operationsRevision + 1,
          }));
        }
      });
      current.onerror = () => {
        if (source !== current || disposed) return;
        current.close();
        source = null;
        failures += 1;
        if (failures === 1) {
          void authApi.me().then(({ user }) => {
            const currentPermissions = user.permissions.slice().sort().join("|");
            if (!disposed && (user.id !== userId || currentPermissions !== permissionSignature)) {
              void retryAuth.current();
            }
          }).catch((error: unknown) => {
            if (!disposed && error instanceof ApiClientError && error.status === 401) {
              void retryAuth.current();
            }
          });
        }
        setState((previous) => ({
          ...previous,
          status: failures >= 2 ? "fallback" : "reconnecting",

---

# web/src/features/auth/login-page.tsx L15-44
export function LoginPage() {
  const auth = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const returnTo = getSafeReturnTo(location.search);

  if (auth.status === "loading") {
    return <AppStatus message="Đang kiểm tra phiên đăng nhập..." />;
  }

  if (auth.status === "error") {
    return (
      <AppStatus
        message="Không thể kết nối tới hệ thống."
        onRetry={() => void auth.retry()}
      />
    );
  }

  if (auth.status === "authenticated") {
    return <Navigate to={returnTo} replace />;
  }


---

# web/src/app/protected-route.tsx L7-11
type ProtectedRouteProps = {
  children: ReactNode;
  permission?: string;
};


---

# web/src/features/admin/roles/permission-picker.tsx L12-17
type PermissionGroup = {
  module: string;
  permissions: Permission[];
  sortOrder: number;
};


---

# src/gps_density/roles/repository.py L37-42
class PermissionView:
    key: str
    title_vi: str
    description_vi: str
    module: str
    sort_order: int

---

# src/gps_density/roles/schemas.py L17-19
class PermissionListResponse(BaseModel):
    items: tuple[PermissionResponse, ...]
    total: int
````


## s_a0f396c2140e64bf — I08

**Câu hỏi:** Which code is affected if renew_reconciliation_lease starts raising an exception instead of returning False when the lease is lost?

**Ý gold (2):**

1. OperationsRepository.renew_reconciliation_lease and its only direct caller _LeaseKeeper._run, which already turns a False result into ReconciliationLeaseLostError inside a catch-all that stores the error and stops the keeper
2. a raised exception would follow the same path.

**Ngữ cảnh:**

````text
# src/gps_density/operations/backfill_worker.py L29-30
class ReconciliationLeaseLostError(RuntimeError):
    """Raised when a worker can no longer prove ownership of a job."""

---

# src/gps_density/operations/backfill_worker.py L66-70
    def raise_if_failed(self) -> None:
        with self._error_lock:
            error = self._error
        if error is not None:
            raise ReconciliationLeaseLostError(str(error)) from error

---

# src/gps_density/operations/repository.py L1075-1098
    def renew_reconciliation_lease(
        self,
        job_id: int,
        worker_instance_id: str,
        now: datetime,
        *,
        lease_seconds: int,
    ) -> bool:
        if lease_seconds <= 0:
            raise ValueError("lease_seconds must be greater than zero")
        with self._session_factory.begin() as session:
            result = session.execute(
                update(BackfillJob)
                .where(
                    BackfillJob.id == job_id,
                    BackfillJob.status == JobStatus.RUNNING,
                    BackfillJob.worker_instance_id == worker_instance_id,
                )
                .values(
                    lease_expires_at=now + timedelta(seconds=lease_seconds),
                    updated_at=now,
                )
            )
            return int(result.rowcount or 0) == 1

---

# src/gps_density/operations/repository.py L1267-1343
    def recover_expired_reconciliation_leases(
        self,
        now: datetime,
        *,
        max_attempts: int = RECONCILIATION_MAX_ATTEMPTS,
    ) -> int:
        if max_attempts <= 0:
            raise ValueError("max_attempts must be greater than zero")
        with self._session_factory.begin() as session:
            rows = session.execute(
                select(BackfillJob, BackfillRun)
                .join(BackfillRun, BackfillRun.id == BackfillJob.run_id)
                .where(
                    BackfillJob.status == JobStatus.RUNNING,
                    BackfillJob.lease_expires_at <= now,
                    BackfillRun.status.in_(
                        (RunStatus.RUNNING, RunStatus.CANCELLING)
                    ),
                    BackfillRun.trigger_source.in_(BACKGROUND_TRIGGER_SOURCES),
                )
                .order_by(BackfillJob.id)
                .with_for_update(skip_locked=True, of=BackfillJob)
            ).all()
            cancelling_run_ids: set[int] = set()
            failed_run_ids: set[int] = set()
            locked_run_ids: set[int] = set()
            for job, run in rows:
                worker_instance_id = job.worker_instance_id
                cancelling = run.status is RunStatus.CANCELLING
                exhausted = not cancelling and job.attempts_in_run >= max_attempts
                if cancelling:
                    job.status = JobStatus.CANCELLED
                    job.last_error = None
                elif exhausted:
                    job.status = JobStatus.FAILED
                    job.last_error = (
                        f"Background lease expired after {max_attempts} attempts"
                    )
                else:
                    job.status = JobStatus.RETRY
                    job.last_error = "Background lease expired"
                job.next_retry_at = now if job.status is JobStatus.RETRY else None
                job.lease_expires_at = None
                job.worker_instance_id = None
                job.finished_at = now if cancelling or exhausted else None
                job.updated_at = now
                if cancelling:
                    cancelling_run_ids.add(run.id)
                elif exhausted:
                    if run.id not in locked_run_ids:
                        session.get(
                            BackfillRun,
                            run.id,
                            with_for_update=True,
                            populate_existing=True,
                        )
                        locked_run_ids.add(run.id)
                    run.failed_job_count += 1
                    if run.last_error is None:
                        run.last_error = job.last_error
                    failed_run_ids.add(run.id)
                if worker_instance_id is not None:
                    self._clear_worker_job(
                        session,
                        worker_instance_id,
                        job.id,
                        job.vehicle_id,
                        now,
                        processed=False,
                    )
            for run_id in cancelling_run_ids | failed_run_ids:
                self._finalize_reconciliation_run_if_terminal(
                    session,
                    run_id,
                    now,
                )
            return len(rows)

---

# src/gps_density/operations/live_worker.py L29-30
class LiveLeaseLostError(RuntimeError):
    """Raised when a worker can no longer prove ownership of its live claim."""

---

# src/gps_density/operations/backfill_worker.py L72-89
    def _run(self) -> None:
        while not self._stop_event.wait(self._refresh_seconds):
            try:
                renewed = self._repository.renew_reconciliation_lease(
                    self._job_id,
                    self._worker_instance_id,
                    self._now(),
                    lease_seconds=self._lease_seconds,
                )
                if not renewed:
                    raise ReconciliationLeaseLostError(
                        f"Reconciliation lease ownership lost for job {self._job_id}"
                    )
            except BaseException as error:
                with self._error_lock:
                    self._error = error
                self._stop_event.set()
                return

---

# src/gps_density/operations/backfill_worker.py L33-89
class _LeaseKeeper:
    def __init__(
        self,
        repository: OperationsRepository,
        *,
        job_id: int,
        worker_instance_id: str,
        lease_seconds: int,
        refresh_seconds: float,
        now: Callable[[], datetime],
    ) -> None:
        self._repository = repository
        self._job_id = job_id
        self._worker_instance_id = worker_instance_id
        self._lease_seconds = lease_seconds
        self._refresh_seconds = refresh_seconds
        self._now = now
        self._stop_event = Event()
        self._error_lock = Lock()
        self._error: BaseException | None = None
        self._thread = Thread(
            target=self._run,
            name=f"{worker_instance_id}-backfill-lease-{job_id}",
            daemon=True,
        )

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        self._thread.join()

    def raise_if_failed(self) -> None:
        with self._error_lock:
            error = self._error
        if error is not None:
            raise ReconciliationLeaseLostError(str(error)) from error

    def _run(self) -> None:
        while not self._stop_event.wait(self._refresh_seconds):
            try:
                renewed = self._repository.renew_reconciliation_lease(
                    self._job_id,
                    self._worker_instance_id,
                    self._now(),
                    lease_seconds=self._lease_seconds,
                )
                if not renewed:
                    raise ReconciliationLeaseLostError(
                        f"Reconciliation lease ownership lost for job {self._job_id}"
                    )
            except BaseException as error:
                with self._error_lock:
                    self._error = error
                self._stop_event.set()
                return

---

# src/gps_density/operations/live_worker.py L71-75
    def raise_if_failed(self) -> None:
        with self._error_lock:
            error = self._error
        if error is not None:
            raise LiveLeaseLostError(str(error)) from error

---

# src/gps_density/operations/live_worker.py L77-94
    def _run(self) -> None:
        while not self._stop_event.wait(self._refresh_seconds):
            try:
                renewed = self._repository.renew_live_lease(
                    self._vehicle_id,
                    self._worker_instance_id,
                    self._now(),
                    lease_seconds=self._lease_seconds,
                )
                if not renewed:
                    raise LiveLeaseLostError(
                        f"Live lease ownership lost for vehicle {self._vehicle_id}"
                    )
            except BaseException as error:
                with self._error_lock:
                    self._error = error
                self._stop_event.set()
                return

---

# src/gps_density/operations/repository.py L2505-2569
    def _finalize_reconciliation_run_if_terminal(
        session: Session,
        run_id: int,
        finished_at: datetime,
        *,
        refresh_progress: bool = False,
    ) -> int:
        run = session.get(BackfillRun, run_id, with_for_update=True)
        if (
            run is None
            or run.status not in (RunStatus.RUNNING, RunStatus.CANCELLING)
            or run.trigger_source not in BACKGROUND_TRIGGER_SOURCES
        ):
            return 0
        if (
            not refresh_progress
            and run.status is RunStatus.RUNNING
            and run.completed_job_count + run.failed_job_count < run.job_count
        ):
            return 0
        metrics = session.execute(
            select(
                func.count(BackfillJob.id),
                func.count(BackfillJob.id).filter(
                    BackfillJob.status == JobStatus.COMPLETED
                ),
                func.count(BackfillJob.id).filter(
                    BackfillJob.status == JobStatus.FAILED
                ),
                func.count(BackfillJob.id).filter(
                    BackfillJob.status.in_(
                        (JobStatus.PENDING, JobStatus.RUNNING, JobStatus.RETRY)
                    )
                ),
                func.coalesce(func.sum(BackfillJob.points_received), 0),
                func.coalesce(func.sum(BackfillJob.points_upserted), 0),
            ).where(BackfillJob.run_id == run_id)
        ).one()
        job_count = int(metrics[0])
        completed_count = int(metrics[1])
        failed_count = int(metrics[2])
        active_count = int(metrics[3])
        run.job_count = job_count
        run.completed_job_count = completed_count
        run.failed_job_count = failed_count
        run.points_received = int(metrics[4])
        run.points_upserted = int(metrics[5])
        if active_count:
            return 0
        if run.status is RunStatus.CANCELLING:
            run.status = RunStatus.CANCELLED
            run.finished_at = finished_at
            run.last_error = None
            return 1
        if job_count == 0:
            run.status = RunStatus.INTERRUPTED
            run.finished_at = finished_at
            run.last_error = "Superseded by a newer reconciliation run"
            return 1

        run.status = RunStatus.FAILED if failed_count else RunStatus.COMPLETED
        run.finished_at = finished_at
        if failed_count and run.last_error is None:
            run.last_error = "One or more reconciliation jobs failed"
        return 1

---

# src/gps_density/operations/map_worker.py L80-81
class MapRefreshLeaseLostError(RuntimeError):
    """Raised when a map worker can no longer prove queue ownership."""

---

# src/gps_density/operations/map_worker.py L117-121
    def raise_if_failed(self) -> None:
        with self._error_lock:
            error = self._error
        if error is not None:
            raise MapRefreshLeaseLostError(str(error)) from error

---

# src/gps_density/map_api/builder.py L43-43
    def requeue_failed(self, from_date: date, to_date: date) -> int: ...
````


## s_84ed2885757378e6 — T17

**Câu hỏi:** Trace how the admin Roles tab loads its data when it mounts, from the React hook to the API call functions.

**Ý gold (2):**

1. useRoles
2. → admin-api.ts listRoles and listPermissions, called together via Promise.all when the hook's effect runs.

**Ngữ cảnh:**

````text
# web/src/features/admin/roles/use-roles.ts L21-88
export function useRoles(): RolesState & { reload: () => void } {
  const [revision, setRevision] = useState(0);
  const requestRevision = useRef(0);
  const [state, setState] = useState<RolesState & { loaded: boolean }>({
    roles: [],
    permissions: [],
    initialLoading: true,
    refreshing: false,
    error: null,
    loaded: false,
  });
  const reload = useCallback(() => setRevision((current) => current + 1), []);

  useEffect(() => {
    const controller = new AbortController();
    const currentRevision = ++requestRevision.current;
    setState((current) => ({
      ...current,
      initialLoading: !current.loaded,
      refreshing: current.loaded,
      error: null,
    }));

    void Promise.all([
      adminApi.listRoles(controller.signal),
      adminApi.listPermissions(controller.signal),
    ])
      .then(([roleResponse, permissionResponse]) => {
        if (requestRevision.current !== currentRevision) {
          return;
        }
        setState({
          roles: roleResponse.items,
          permissions: permissionResponse.items,
          initialLoading: false,
          refreshing: false,
          error: null,
          loaded: true,
        });
      })
      .catch((error: unknown) => {
        if (
          requestRevision.current !== currentRevision ||
          (error instanceof DOMException && error.name === "AbortError")
        ) {
          return;
        }
        setState((current) => ({
          ...current,
          initialLoading: false,
          refreshing: false,
          error: normalizeError(error),
          loaded: true,
        }));
      });

    return () => controller.abort();
  }, [revision]);

  return {
    roles: state.roles,
    permissions: state.permissions,
    initialLoading: state.initialLoading,
    refreshing: state.refreshing,
    error: state.error,
    reload,
  };
}

---

# web/src/features/admin/roles/roles-tab.tsx L14-93
export function RolesTab() {
  const auth = useAuth();
  const state = useRoles();
  const [search, setSearch] = useState("");
  const [roleModal, setRoleModal] = useState<
    | { mode: "create" }
    | { mode: "edit" | "view"; role: RoleSummary }
    | null
  >(null);
  const [deleteTarget, setDeleteTarget] = useState<RoleSummary | null>(null);
  const [deleteBusy, setDeleteBusy] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [notification, setNotification] = useState<string | null>(null);
  const deleteLock = useRef(false);
  const normalizedSearch = search.trim().toLocaleLowerCase("vi");
  const filteredRoles = useMemo(() => {
    if (!normalizedSearch) {
      return state.roles;
    }
    return state.roles.filter((role) =>
      `${role.name} ${role.description}`.toLocaleLowerCase("vi").includes(normalizedSearch));
  }, [normalizedSearch, state.roles]);

  const finishMutation = (message: string) => {
    setRoleModal(null);
    setNotification(message);
    state.reload();
  };

  const openDelete = (role: RoleSummary) => {
    setDeleteError(null);
    setDeleteTarget(role);
  };

  const handleDelete = async () => {
    if (!deleteTarget || deleteLock.current) {
      return;
    }
    deleteLock.current = true;
    setDeleteBusy(true);
    setDeleteError(null);
    try {
      await adminApi.deleteRole(deleteTarget.id);
      setDeleteTarget(null);
      setNotification("Đã xóa vai trò.");
      state.reload();
    } catch (error) {
      setDeleteError(
        error instanceof ApiClientError ? error.message : "Yêu cầu không thể hoàn tất.",
      );
      if (error instanceof ApiClientError && error.code === "ROLE_IN_USE") {
        state.reload();
      }
    } finally {
      deleteLock.current = false;
      setDeleteBusy(false);
    }
  };

  const content = (() => {
    if (state.initialLoading) {
      return <StatusMessage kind="loading" title="Đang tải vai trò..." />;
    }
    if (state.error && state.roles.length === 0) {
      return (
        <StatusMessage
          kind="error"
          title="Không tải được danh sách vai trò"
          message={state.error.message}
          onRetry={state.reload}
        />
      );
    }
    if (filteredRoles.length === 0) {
      return <StatusMessage kind="empty" title="Chưa có vai trò phù hợp" />;
    }
    return (
      <>
        {state.error ? (
          <StatusMessage

---

# web/src/features/admin/roles/use-roles.ts L7-14
type RolesState = {
  roles: RoleSummary[];
  permissions: Permission[];
  initialLoading: boolean;
  refreshing: boolean;
  error: ApiClientError | null;
};


---

# web/src/features/admin/admin-page.tsx L11-36
export function AdminPage() {
  const auth = useAuth();
  const location = useLocation();
  const activeTitle = location.pathname.startsWith("/admin/roles")
    ? "Quản trị vai trò"
    : "Quản trị tài khoản";

  return (
    <section className="admin-page" aria-labelledby="admin-page-title">
      <header className="admin-page-header">
        <h1 id="admin-page-title">{activeTitle}</h1>
        <nav className="admin-tabs" aria-label="Chức năng quản trị">
          {ADMIN_TABS.filter((tab) => auth.hasPermission(tab.permission)).map((tab) => (
            <NavLink key={tab.key} to={tab.path}>
              {tab.title}
            </NavLink>
          ))}
        </nav>
      </header>
      <div className="admin-tab-content">
        <Outlet />
      </div>
    </section>
  );
}


---

# web/src/features/admin/accounts/accounts-tab.tsx L42-121
export function AccountsTab() {
  const auth = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const searchFromUrl = searchParams.get("search") ?? "";
  const [searchDraft, setSearchDraft] = useState(searchFromUrl);
  const filters = useMemo<AccountFilters>(() => ({
    search: searchFromUrl,
    status: readStatus(searchParams.get("status")),
    roleId: searchParams.get("role") || null,
    page: readPage(searchParams.get("page")),
    pageSize: PAGE_SIZE,
  }), [searchFromUrl, searchParams]);
  const state = useAccounts(filters);
  const isSystemAdmin = auth.user?.roles.includes("System Administrator") ?? false;
  const assignableRoles = isSystemAdmin
    ? state.roleOptions
    : state.roleOptions.filter((role) => !role.is_system);
  const [formAction, setFormAction] = useState<
    | { mode: "create" }
    | { mode: "edit-name" | "assign-roles" | "set-password"; account: Account }
    | null
  >(null);
  const [accountAction, setAccountAction] = useState<AccountAction>(null);
  const [notification, setNotification] = useState<string | null>(null);

  const canCreate = auth.hasPermission("accounts.create") &&
    auth.hasPermission("accounts.roles.assign");
  const hasAnyRowAction = [
    "accounts.update",
    "accounts.roles.assign",
    "accounts.password.set",
    "accounts.activate",
    "accounts.activation.send",
    "accounts.sessions.revoke",
  ].some(auth.hasPermission);

  const finishMutation = (message: string) => {
    setFormAction(null);
    setAccountAction(null);
    setNotification(message);
    state.reload();
  };

  const buildRowActions = (account: Account): RowAction[] => {
    if (!isSystemAdmin && account.roles.some((role) => role.is_system)) {
      return [];
    }
    const actions: RowAction[] = [];
    if (auth.hasPermission("accounts.update")) {
      actions.push({
        key: "edit-name",
        label: "Sửa tên hiển thị",
        icon: Pencil,
        onSelect: () => setFormAction({ mode: "edit-name", account }),
      });
    }
    if (auth.hasPermission("accounts.roles.assign")) {
      actions.push({
        key: "assign-roles",
        label: "Gán vai trò",
        icon: ShieldCheck,
        onSelect: () => setFormAction({ mode: "assign-roles", account }),
      });
    }
    if (auth.hasPermission("accounts.password.set")) {
      actions.push({
        key: "set-password",
        label: "Đặt mật khẩu",
        icon: KeyRound,
        onSelect: () => setFormAction({ mode: "set-password", account }),
      });
    }
    if (account.status === "pending_activation" && auth.hasPermission("accounts.activate")) {
      actions.push({
        key: "activate",
        label: "Kích hoạt thủ công",
        icon: BadgeCheck,
        onSelect: () => setAccountAction({ type: "activate", account }),
      });
    }

---

# web/src/features/admin/roles/role-form-modal.tsx L24-103
export function RoleFormModal(props: RoleFormModalProps) {
  const role = props.mode === "create" ? null : props.role;
  const [detailRevision, setDetailRevision] = useState(0);
  const [detail, setDetail] = useState<RoleDetail | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [selectedKeys, setSelectedKeys] = useState<string[]>([]);
  const [version, setVersion] = useState(1);
  const [loadingDetail, setLoadingDetail] = useState(props.mode !== "create");
  const [detailError, setDetailError] = useState<string | null>(null);
  const [nameError, setNameError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const submitLock = useRef(false);

  const applyDetail = (value: RoleDetail) => {
    setDetail(value);
    setName(value.name);
    setDescription(value.description);
    setSelectedKeys(value.permission_keys);
    setVersion(value.version);
  };

  useEffect(() => {
    if (!role) {
      return;
    }
    const controller = new AbortController();
    setLoadingDetail(true);
    setDetailError(null);
    void adminApi.getRole(role.id, controller.signal)
      .then((value) => {
        applyDetail(value);
        setLoadingDetail(false);
      })
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === "AbortError") {
          return;
        }
        setDetailError(
          error instanceof ApiClientError ? error.message : "Không tải được chi tiết vai trò.",
        );
        setLoadingDetail(false);
      });
    return () => controller.abort();
  }, [role?.id, detailRevision]);

  const reloadAfterConflict = async () => {
    if (!role) {
      return;
    }
    try {
      const latest = await adminApi.getRole(role.id);
      applyDetail(latest);
      setFormError(CONFLICT_MESSAGE);
    } catch (error) {
      setFormError(
        error instanceof ApiClientError
          ? error.message
          : "Không thể tải lại dữ liệu mới nhất.",
      );
    }
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (submitLock.current) {
      return;
    }
    const normalizedName = name.trim();
    if (!normalizedName) {
      setNameError("Vui lòng nhập tên vai trò.");
      return;
    }

    submitLock.current = true;
    setSubmitting(true);
    setNameError(null);
    setFormError(null);
    try {

---

# web/src/features/admin/accounts/accounts-tab.tsx L33-37
function readPage(value: string | null): number {
  const parsed = Number(value);
  return Number.isInteger(parsed) && parsed > 0 ? parsed : 1;
}


---

# web/src/features/admin/accounts/accounts-tab.tsx L38-41
function readStatus(value: string | null): UserStatus | null {
  return value && VALID_STATUSES.has(value as UserStatus) ? value as UserStatus : null;
}


---

# web/src/features/admin/roles/use-roles.ts L15-20
function normalizeError(error: unknown): ApiClientError {
  return error instanceof ApiClientError
    ? error
    : new ApiClientError(0, "NETWORK_ERROR", "Không thể kết nối tới máy chủ.");
}


---

# web/src/features/auth/auth-context.tsx L93-99
export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (!value) {
    throw new Error("useAuth phải được dùng bên trong AuthProvider");
  }
  return value;
}

---

# web/src/features/admin/admin-types.ts L94-96
export type UpdateRoleInput = RoleInput & {
  version: number;
};
````


## s_f41a5ab2454ff33d — T17

**Câu hỏi:** Trace how the admin Roles tab loads its data when it mounts, from the React hook to the API call functions.

**Ý gold (2):**

1. useRoles
2. → admin-api.ts listRoles and listPermissions, called together via Promise.all when the hook's effect runs.

**Ngữ cảnh:**

````text
# web/src/features/admin/roles/use-roles.ts L21-88
export function useRoles(): RolesState & { reload: () => void } {
  const [revision, setRevision] = useState(0);
  const requestRevision = useRef(0);
  const [state, setState] = useState<RolesState & { loaded: boolean }>({
    roles: [],
    permissions: [],
    initialLoading: true,
    refreshing: false,
    error: null,
    loaded: false,
  });
  const reload = useCallback(() => setRevision((current) => current + 1), []);

  useEffect(() => {
    const controller = new AbortController();
    const currentRevision = ++requestRevision.current;
    setState((current) => ({
      ...current,
      initialLoading: !current.loaded,
      refreshing: current.loaded,
      error: null,
    }));

    void Promise.all([
      adminApi.listRoles(controller.signal),
      adminApi.listPermissions(controller.signal),
    ])
      .then(([roleResponse, permissionResponse]) => {
        if (requestRevision.current !== currentRevision) {
          return;
        }
        setState({
          roles: roleResponse.items,
          permissions: permissionResponse.items,
          initialLoading: false,
          refreshing: false,
          error: null,
          loaded: true,
        });
      })
      .catch((error: unknown) => {
        if (
          requestRevision.current !== currentRevision ||
          (error instanceof DOMException && error.name === "AbortError")
        ) {
          return;
        }
        setState((current) => ({
          ...current,
          initialLoading: false,
          refreshing: false,
          error: normalizeError(error),
          loaded: true,
        }));
      });

    return () => controller.abort();
  }, [revision]);

  return {
    roles: state.roles,
    permissions: state.permissions,
    initialLoading: state.initialLoading,
    refreshing: state.refreshing,
    error: state.error,
    reload,
  };
}

---

# web/src/features/admin/roles/roles-tab.tsx L14-93
export function RolesTab() {
  const auth = useAuth();
  const state = useRoles();
  const [search, setSearch] = useState("");
  const [roleModal, setRoleModal] = useState<
    | { mode: "create" }
    | { mode: "edit" | "view"; role: RoleSummary }
    | null
  >(null);
  const [deleteTarget, setDeleteTarget] = useState<RoleSummary | null>(null);
  const [deleteBusy, setDeleteBusy] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [notification, setNotification] = useState<string | null>(null);
  const deleteLock = useRef(false);
  const normalizedSearch = search.trim().toLocaleLowerCase("vi");
  const filteredRoles = useMemo(() => {
    if (!normalizedSearch) {
      return state.roles;
    }
    return state.roles.filter((role) =>
      `${role.name} ${role.description}`.toLocaleLowerCase("vi").includes(normalizedSearch));
  }, [normalizedSearch, state.roles]);

  const finishMutation = (message: string) => {
    setRoleModal(null);
    setNotification(message);
    state.reload();
  };

  const openDelete = (role: RoleSummary) => {
    setDeleteError(null);
    setDeleteTarget(role);
  };

  const handleDelete = async () => {
    if (!deleteTarget || deleteLock.current) {
      return;
    }
    deleteLock.current = true;
    setDeleteBusy(true);
    setDeleteError(null);
    try {
      await adminApi.deleteRole(deleteTarget.id);
      setDeleteTarget(null);
      setNotification("Đã xóa vai trò.");
      state.reload();
    } catch (error) {
      setDeleteError(
        error instanceof ApiClientError ? error.message : "Yêu cầu không thể hoàn tất.",
      );
      if (error instanceof ApiClientError && error.code === "ROLE_IN_USE") {
        state.reload();
      }
    } finally {
      deleteLock.current = false;
      setDeleteBusy(false);
    }
  };

  const content = (() => {
    if (state.initialLoading) {
      return <StatusMessage kind="loading" title="Đang tải vai trò..." />;
    }
    if (state.error && state.roles.length === 0) {
      return (
        <StatusMessage
          kind="error"
          title="Không tải được danh sách vai trò"
          message={state.error.message}
          onRetry={state.reload}
        />
      );
    }
    if (filteredRoles.length === 0) {
      return <StatusMessage kind="empty" title="Chưa có vai trò phù hợp" />;
    }
    return (
      <>
        {state.error ? (
          <StatusMessage

---

# web/src/features/admin/roles/use-roles.ts L7-14
type RolesState = {
  roles: RoleSummary[];
  permissions: Permission[];
  initialLoading: boolean;
  refreshing: boolean;
  error: ApiClientError | null;
};


---

# web/src/features/admin/admin-page.tsx L11-36
export function AdminPage() {
  const auth = useAuth();
  const location = useLocation();
  const activeTitle = location.pathname.startsWith("/admin/roles")
    ? "Quản trị vai trò"
    : "Quản trị tài khoản";

  return (
    <section className="admin-page" aria-labelledby="admin-page-title">
      <header className="admin-page-header">
        <h1 id="admin-page-title">{activeTitle}</h1>
        <nav className="admin-tabs" aria-label="Chức năng quản trị">
          {ADMIN_TABS.filter((tab) => auth.hasPermission(tab.permission)).map((tab) => (
            <NavLink key={tab.key} to={tab.path}>
              {tab.title}
            </NavLink>
          ))}
        </nav>
      </header>
      <div className="admin-tab-content">
        <Outlet />
      </div>
    </section>
  );
}


---

# web/src/features/admin/accounts/accounts-tab.tsx L42-121
export function AccountsTab() {
  const auth = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const searchFromUrl = searchParams.get("search") ?? "";
  const [searchDraft, setSearchDraft] = useState(searchFromUrl);
  const filters = useMemo<AccountFilters>(() => ({
    search: searchFromUrl,
    status: readStatus(searchParams.get("status")),
    roleId: searchParams.get("role") || null,
    page: readPage(searchParams.get("page")),
    pageSize: PAGE_SIZE,
  }), [searchFromUrl, searchParams]);
  const state = useAccounts(filters);
  const isSystemAdmin = auth.user?.roles.includes("System Administrator") ?? false;
  const assignableRoles = isSystemAdmin
    ? state.roleOptions
    : state.roleOptions.filter((role) => !role.is_system);
  const [formAction, setFormAction] = useState<
    | { mode: "create" }
    | { mode: "edit-name" | "assign-roles" | "set-password"; account: Account }
    | null
  >(null);
  const [accountAction, setAccountAction] = useState<AccountAction>(null);
  const [notification, setNotification] = useState<string | null>(null);

  const canCreate = auth.hasPermission("accounts.create") &&
    auth.hasPermission("accounts.roles.assign");
  const hasAnyRowAction = [
    "accounts.update",
    "accounts.roles.assign",
    "accounts.password.set",
    "accounts.activate",
    "accounts.activation.send",
    "accounts.sessions.revoke",
  ].some(auth.hasPermission);

  const finishMutation = (message: string) => {
    setFormAction(null);
    setAccountAction(null);
    setNotification(message);
    state.reload();
  };

  const buildRowActions = (account: Account): RowAction[] => {
    if (!isSystemAdmin && account.roles.some((role) => role.is_system)) {
      return [];
    }
    const actions: RowAction[] = [];
    if (auth.hasPermission("accounts.update")) {
      actions.push({
        key: "edit-name",
        label: "Sửa tên hiển thị",
        icon: Pencil,
        onSelect: () => setFormAction({ mode: "edit-name", account }),
      });
    }
    if (auth.hasPermission("accounts.roles.assign")) {
      actions.push({
        key: "assign-roles",
        label: "Gán vai trò",
        icon: ShieldCheck,
        onSelect: () => setFormAction({ mode: "assign-roles", account }),
      });
    }
    if (auth.hasPermission("accounts.password.set")) {
      actions.push({
        key: "set-password",
        label: "Đặt mật khẩu",
        icon: KeyRound,
        onSelect: () => setFormAction({ mode: "set-password", account }),
      });
    }
    if (account.status === "pending_activation" && auth.hasPermission("accounts.activate")) {
      actions.push({
        key: "activate",
        label: "Kích hoạt thủ công",
        icon: BadgeCheck,
        onSelect: () => setAccountAction({ type: "activate", account }),
      });
    }

---

# web/src/features/admin/admin-api.ts L105-111
export function getRole(
  roleId: string,
  signal?: AbortSignal,
): Promise<RoleDetail> {
  return apiRequest(`/api/v1/roles/${roleId}`, { signal });
}


---

# web/src/features/admin/admin-types.ts L70-74
export type RoleListResponse = {
  items: RoleSummary[];
  total: number;
};


---

# web/src/features/admin/admin-api.ts L101-104
export function listRoles(signal?: AbortSignal): Promise<RoleListResponse> {
  return apiRequest("/api/v1/roles", { signal });
}


---

# web/src/features/admin/admin-types.ts L29-33
export type RoleOptionListResponse = {
  items: RoleOption[];
  total: number;
};


---

# web/src/features/admin/admin-types.ts L66-69
export type RoleDetail = RoleSummary & {
  permission_keys: string[];
};


---

# web/src/features/admin/roles/role-form-modal.tsx L24-103
export function RoleFormModal(props: RoleFormModalProps) {
  const role = props.mode === "create" ? null : props.role;
  const [detailRevision, setDetailRevision] = useState(0);
  const [detail, setDetail] = useState<RoleDetail | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [selectedKeys, setSelectedKeys] = useState<string[]>([]);
  const [version, setVersion] = useState(1);
  const [loadingDetail, setLoadingDetail] = useState(props.mode !== "create");
  const [detailError, setDetailError] = useState<string | null>(null);
  const [nameError, setNameError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const submitLock = useRef(false);

  const applyDetail = (value: RoleDetail) => {
    setDetail(value);
    setName(value.name);
    setDescription(value.description);
    setSelectedKeys(value.permission_keys);
    setVersion(value.version);
  };

  useEffect(() => {
    if (!role) {
      return;
    }
    const controller = new AbortController();
    setLoadingDetail(true);
    setDetailError(null);
    void adminApi.getRole(role.id, controller.signal)
      .then((value) => {
        applyDetail(value);
        setLoadingDetail(false);
      })
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === "AbortError") {
          return;
        }
        setDetailError(
          error instanceof ApiClientError ? error.message : "Không tải được chi tiết vai trò.",
        );
        setLoadingDetail(false);
      });
    return () => controller.abort();
  }, [role?.id, detailRevision]);

  const reloadAfterConflict = async () => {
    if (!role) {
      return;
    }
    try {
      const latest = await adminApi.getRole(role.id);
      applyDetail(latest);
      setFormError(CONFLICT_MESSAGE);
    } catch (error) {
      setFormError(
        error instanceof ApiClientError
          ? error.message
          : "Không thể tải lại dữ liệu mới nhất.",
      );
    }
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (submitLock.current) {
      return;
    }
    const normalizedName = name.trim();
    if (!normalizedName) {
      setNameError("Vui lòng nhập tên vai trò.");
      return;
    }

    submitLock.current = true;
    setSubmitting(true);
    setNameError(null);
    setFormError(null);
    try {

---

# web/src/features/admin/accounts/accounts-tab.tsx L33-37
function readPage(value: string | null): number {
  const parsed = Number(value);
  return Number.isInteger(parsed) && parsed > 0 ? parsed : 1;
}

````


## s_b8396e1579b69db1 — H02

**Câu hỏi:** How does LoginRateLimiter.record_failure decide to block an IP address?

**Ý gold (1):**

1. Under an advisory lock it increments failure_count within login_window_seconds (resetting to 1 when the window expired) and sets blocked_until = now + login_lock_seconds once failure_count >= login_max_failures.

**Ngữ cảnh:**

````text
# src/gps_density/auth/rate_limit.py L89-117
    def record_failure(self, identity_hash: str, *, now: datetime) -> None:
        with self._session_factory.begin() as session:
            self._lock_identity(session, identity_hash)
            bucket = session.get(AuthLoginRateLimit, identity_hash)
            if bucket is None:
                bucket = AuthLoginRateLimit(
                    identity_hash=identity_hash,
                    window_started_at=now,
                    failure_count=0,
                    blocked_until=None,
                    updated_at=now,
                )
                session.add(bucket)

            window_expired = now >= bucket.window_started_at + timedelta(
                seconds=self._settings.login_window_seconds
            )
            if window_expired:
                bucket.window_started_at = now
                bucket.failure_count = 1
                bucket.blocked_until = None
            else:
                bucket.failure_count += 1

            if bucket.failure_count >= self._settings.login_max_failures:
                bucket.blocked_until = now + timedelta(
                    seconds=self._settings.login_lock_seconds
                )
            bucket.updated_at = now

---

# src/gps_density/auth/rate_limit.py L13-92
class LoginRateLimiter:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        settings: AuthSettings,
    ) -> None:
        self._session_factory = session_factory
        self._settings = settings

    def identity_hash(self, ip_address: str | None) -> str:
        identity = ip_address.strip() if ip_address else "unknown"
        return hash_token(f"login-ip:{identity}", self._settings.token_pepper)

    def consume(
        self,
        scope: str,
        identity: str | None,
        *,
        now: datetime,
        limit: int,
        window_seconds: int,
    ) -> bool:
        if limit <= 0 or window_seconds <= 0:
            raise ValueError("Rate limit and window must be greater than zero")
        normalized_identity = identity.strip() if identity else "unknown"
        identity_hash = hash_token(
            f"{scope}:{normalized_identity}",
            self._settings.token_pepper,
        )
        with self._session_factory.begin() as session:
            self._lock_identity(session, identity_hash)
            bucket = session.scalar(
                select(AuthLoginRateLimit)
                .where(AuthLoginRateLimit.identity_hash == identity_hash)
                .with_for_update()
            )
            if bucket is None:
                session.add(
                    AuthLoginRateLimit(
                        identity_hash=identity_hash,
                        window_started_at=now,
                        failure_count=1,
                        blocked_until=None,
                        updated_at=now,
                    )
                )
                return True
            if now >= bucket.window_started_at + timedelta(seconds=window_seconds):
                bucket.window_started_at = now
                bucket.failure_count = 1
                bucket.blocked_until = None
                bucket.updated_at = now
                return True
            if bucket.failure_count >= limit:
                return False
            bucket.failure_count += 1
            bucket.updated_at = now
            return True

    def is_blocked(self, identity_hash: str, *, now: datetime) -> bool:
        with self._session_factory.begin() as session:
            bucket = session.scalar(
                select(AuthLoginRateLimit)
                .where(AuthLoginRateLimit.identity_hash == identity_hash)
                .with_for_update()
            )
            if bucket is None or bucket.blocked_until is None:
                return False
            if bucket.blocked_until > now:
                return True
            bucket.failure_count = 0
            bucket.window_started_at = now
            bucket.blocked_until = None
            bucket.updated_at = now
            return False

    def record_failure(self, identity_hash: str, *, now: datetime) -> None:
        with self._session_factory.begin() as session:
            self._lock_identity(session, identity_hash)
            bucket = session.get(AuthLoginRateLimit, identity_hash)

---

# src/gps_density/auth/models.py L108-123
class AuthLoginRateLimit(Base):
    __tablename__ = "auth_login_rate_limits"
    __table_args__ = (
        CheckConstraint(
            "failure_count >= 0", name="ck_auth_login_rate_limits_failure_count"
        ),
        Index("ix_auth_login_rate_limits_updated_at", "updated_at"),
    )

    identity_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    window_started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    failure_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    blocked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

---

# src/gps_density/auth/repository.py L58-86
    def record_login_failure(
        self,
        user_id: UUID,
        *,
        now: datetime,
        window_seconds: int,
        max_failures: int,
        lock_seconds: int,
    ) -> None:
        with self._session_factory.begin() as session:
            user = session.scalar(
                select(User).where(User.id == user_id).with_for_update()
            )
            if user is None or user.status is not UserStatus.ACTIVE:
                return

            window_started = user.failed_login_window_started_at
            if (
                window_started is None
                or now >= window_started + timedelta(seconds=window_seconds)
            ):
                user.failed_login_count = 1
                user.failed_login_window_started_at = now
            else:
                user.failed_login_count += 1

            if user.failed_login_count >= max_failures:
                user.locked_until = now + timedelta(seconds=lock_seconds)
            user.updated_at = now

---

# src/gps_density/auth/rate_limit.py L119-127
    def record_success(self, identity_hash: str, *, now: datetime) -> None:
        retention_cutoff = now - timedelta(hours=24)
        with self._session_factory.begin() as session:
            session.execute(
                delete(AuthLoginRateLimit).where(
                    (AuthLoginRateLimit.identity_hash == identity_hash)
                    | (AuthLoginRateLimit.updated_at < retention_cutoff)
                )
            )

---

# src/gps_density/auth/repository.py L48-127
class AuthRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def find_user_for_login(self, normalized_email: str) -> User | None:
        with self._session_factory() as session:
            return session.scalar(
                select(User).where(User.normalized_email == normalized_email)
            )

    def record_login_failure(
        self,
        user_id: UUID,
        *,
        now: datetime,
        window_seconds: int,
        max_failures: int,
        lock_seconds: int,
    ) -> None:
        with self._session_factory.begin() as session:
            user = session.scalar(
                select(User).where(User.id == user_id).with_for_update()
            )
            if user is None or user.status is not UserStatus.ACTIVE:
                return

            window_started = user.failed_login_window_started_at
            if (
                window_started is None
                or now >= window_started + timedelta(seconds=window_seconds)
            ):
                user.failed_login_count = 1
                user.failed_login_window_started_at = now
            else:
                user.failed_login_count += 1

            if user.failed_login_count >= max_failures:
                user.locked_until = now + timedelta(seconds=lock_seconds)
            user.updated_at = now

    def create_session(
        self,
        user_id: UUID,
        *,
        access_token_hash: str,
        refresh_token_hash: str,
        now: datetime,
        access_ttl_seconds: int,
        refresh_idle_ttl_seconds: int,
        session_absolute_ttl_seconds: int,
        ip_address: str | None,
        user_agent: str | None,
    ) -> SessionRecord | None:
        result: SessionRecord | None = None
        with self._session_factory.begin() as session:
            user = session.scalar(
                select(User).where(User.id == user_id).with_for_update()
            )
            if (
                user is None
                or user.status is not UserStatus.ACTIVE
                or (user.locked_until is not None and user.locked_until > now)
            ):
                return None

            absolute_expires_at = now + timedelta(
                seconds=session_absolute_ttl_seconds
            )
            refresh_expires_at = min(
                now + timedelta(seconds=refresh_idle_ttl_seconds),
                absolute_expires_at,
            )
            access_expires_at = min(
                now + timedelta(seconds=access_ttl_seconds),
                refresh_expires_at,
            )
            auth_session = AuthSession(
                id=uuid4(),
                user_id=user.id,
                family_id=uuid4(),

---

# src/gps_density/auth/rate_limit.py L130-134
    def _lock_identity(session: Session, identity_hash: str) -> None:
        session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:identity_hash, 0))"),
            {"identity_hash": identity_hash},
        )

---

# src/gps_density/core/config.py L13-26
class AuthSettings:
    database_url: str
    public_origin: str
    api_public_origin: str
    browser_allowed_origins: tuple[str, ...]
    token_pepper: str
    cookie_secure: bool
    trusted_hosts: tuple[str, ...]
    access_ttl_seconds: int = 900
    refresh_idle_ttl_seconds: int = 604_800
    session_absolute_ttl_seconds: int = 2_592_000
    login_window_seconds: int = 900
    login_max_failures: int = 5
    login_lock_seconds: int = 900

---

# src/gps_density/map_api/app.py L18-42
def create_app(
    queries: MapQueries,
    operations_queries: OperationsQueries | None = None,
    *,
    auth_service: AuthService,
    login_rate_limiter: LoginRateLimiter,
    iam_repository: IamRepository,
    auth_settings: AuthSettings,
    account_service: AccountService | None = None,
    role_service: RoleService | None = None,
    dashboard_queries: DashboardQueries | None = None,
    operations_command_service: OperationsCommandService | None = None,
) -> CORSMiddleware:
    return create_api_app(
        map_queries=queries,
        operations_queries=operations_queries,
        operations_command_service=operations_command_service,
        auth_service=auth_service,
        login_rate_limiter=login_rate_limiter,
        iam_repository=iam_repository,
        auth_settings=auth_settings,
        account_service=account_service,
        role_service=role_service,
        dashboard_queries=dashboard_queries,
    )

---

# src/gps_density/auth/service.py L196-201
    def _raise_invalid_credentials() -> None:
        raise AuthFailure(
            "AUTH_INVALID_CREDENTIALS",
            "Email hoặc mật khẩu không đúng.",
            401,
        )

---

# src/gps_density/eupfin/models.py L52-53
class Base(DeclarativeBase):
    pass

---

# src/gps_density/auth/service.py L20-22
class ClientContext:
    ip_address: str | None
    user_agent: str | None

---

# src/gps_density/map_api/filters.py L8-9
class MapFilterError(ValueError):
    """Raised when an API filter cannot be safely queried."""

---

# src/gps_density/map_api/builder.py L43-43
    def requeue_failed(self, from_date: date, to_date: date) -> int: ...
````


## s_cf873348ccadb058 — L09

**Câu hỏi:** Which standalone IAM repository method takes only a user id and returns that user's effective permission keys, granted through their roles, as a frozenset?

**Ý gold (1):**

1. iam/repository.py IamRepository.effective_permissions: joins Permission -> RolePermission -> UserRole filtered by the user id and returns the keys as a frozenset.

**Ngữ cảnh:**

````text
# src/gps_density/iam/repository.py L119-130
    def effective_permissions(self, user_id: UUID) -> frozenset[str]:
        with self._session_factory() as session:
            keys = session.scalars(
                select(Permission.key)
                .join(
                    RolePermission,
                    RolePermission.permission_key == Permission.key,
                )
                .join(UserRole, UserRole.role_id == RolePermission.role_id)
                .where(UserRole.user_id == user_id)
            ).all()
            return frozenset(keys)

---

# src/gps_density/iam/repository.py L45-124
class IamRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def find_user_by_email(self, normalized_email: str) -> User | None:
        with self._session_factory() as session:
            return session.scalar(
                select(User).where(User.normalized_email == normalized_email)
            )

    def create_system_admin(
        self,
        *,
        email: str,
        normalized_email: str,
        display_name: str,
        password_hash: str,
        now: datetime,
    ) -> User:
        with self._session_factory.begin() as session:
            role = session.scalar(
                select(Role)
                .where(Role.id == SYSTEM_ADMIN_ROLE_ID)
                .with_for_update()
            )
            if role is None:
                raise RuntimeError("System Administrator role is missing")

            existing_admin_id = session.scalar(
                select(User.id)
                .join(UserRole, UserRole.user_id == User.id)
                .where(UserRole.role_id == SYSTEM_ADMIN_ROLE_ID)
                .limit(1)
            )
            if existing_admin_id is not None:
                raise SystemAdminAlreadyExists()

            user = User(
                email=email,
                normalized_email=normalized_email,
                display_name=display_name,
                password_hash=password_hash,
                status=UserStatus.ACTIVE,
                activated_at=now,
                created_at=now,
                updated_at=now,
            )
            session.add(user)
            session.flush()
            session.add(
                UserRole(
                    user_id=user.id,
                    role_id=role.id,
                    assigned_at=now,
                )
            )
            session.add(
                SecurityAuditEvent(
                    actor_user_id=None,
                    action="system_admin.bootstrap",
                    target_type="user",
                    target_id=str(user.id),
                    result="success",
                    request_id=None,
                    ip_address=None,
                    changes_json=sanitize_audit_changes(
                        {"email": normalized_email}
                    ),
                    created_at=now,
                )
            )
            session.flush()
            return user

    def effective_permissions(self, user_id: UUID) -> frozenset[str]:
        with self._session_factory() as session:
            keys = session.scalars(
                select(Permission.key)
                .join(
                    RolePermission,

---

# src/gps_density/iam/permissions.py L192-193
def permission_keys() -> tuple[str, ...]:
    return tuple(item.key for item in PERMISSIONS)

---

# src/gps_density/iam/service.py L17-24
class SystemAdminAccount:
    id: UUID
    email: str
    normalized_email: str
    display_name: str
    status: UserStatus
    role_name: str
    permission_keys: frozenset[str]

---

# src/gps_density/auth/repository.py L26-32
class IdentityRecord:
    user_id: UUID
    email: str
    display_name: str
    role_names: tuple[str, ...]
    permission_keys: frozenset[str]
    session_id: UUID

---

# src/gps_density/auth/router.py L213-220
def _user_response(principal: Principal) -> AuthUserResponse:
    return AuthUserResponse(
        id=principal.user_id,
        email=principal.email,
        display_name=principal.display_name,
        roles=principal.role_names,
        permissions=tuple(sorted(principal.permission_keys)),
    )

---

# src/gps_density/auth/repository.py L335-364
    def _identity_record(
        self, session: Session, user: User, session_id: UUID
    ) -> IdentityRecord:
        role_names = tuple(
            session.scalars(
                select(Role.name)
                .join(UserRole, UserRole.role_id == Role.id)
                .where(UserRole.user_id == user.id)
                .order_by(Role.normalized_name)
            ).all()
        )
        permission_keys = frozenset(
            session.scalars(
                select(Permission.key)
                .join(
                    RolePermission,
                    RolePermission.permission_key == Permission.key,
                )
                .join(UserRole, UserRole.role_id == RolePermission.role_id)
                .where(UserRole.user_id == user.id)
            ).all()
        )
        return IdentityRecord(
            user_id=user.id,
            email=user.email,
            display_name=user.display_name,
            role_names=role_names,
            permission_keys=permission_keys,
            session_id=session_id,
        )

---

# src/gps_density/roles/schemas.py L34-35
class RoleDetailResponse(RoleSummaryResponse):
    permission_keys: tuple[str, ...]

---

# src/gps_density/iam/repository.py L26-31
class ReadinessPermission:
    key: str
    title_vi: str
    description_vi: str
    module: str
    sort_order: int

---

# src/gps_density/accounts/repository.py L581-606
    def _roles_by_user(
        session: Session,
        user_ids: tuple[UUID, ...],
    ) -> dict[UUID, tuple[AccountRoleSummary, ...]]:
        if not user_ids:
            return {}
        rows = session.execute(
            select(
                UserRole.user_id,
                Role.id,
                Role.name,
                Role.is_system,
            )
            .join(Role, Role.id == UserRole.role_id)
            .where(UserRole.user_id.in_(user_ids))
            .order_by(UserRole.user_id, Role.normalized_name, Role.id)
        ).all()
        grouped: dict[UUID, list[AccountRoleSummary]] = {}
        for user_id, role_id, name, is_system in rows:
            grouped.setdefault(user_id, []).append(
                AccountRoleSummary(role_id, name, is_system)
            )
        return {
            user_id: tuple(role_items)
            for user_id, role_items in grouped.items()
        }

---

# web/src/features/admin/admin-types.ts L66-69
export type RoleDetail = RoleSummary & {
  permission_keys: string[];
};


---

# src/gps_density/roles/router.py L129-147
    def list_permissions(
        principal: Annotated[
            Principal, Depends(require_permission("roles.view"))
        ],
    ) -> PermissionListResponse:
        permissions = role_service.list_permissions()
        return PermissionListResponse(
            items=tuple(
                PermissionResponse(
                    key=item.key,
                    title_vi=item.title_vi,
                    description_vi=item.description_vi,
                    module=item.module,
                    sort_order=item.sort_order,
                )
                for item in permissions
            ),
            total=len(permissions),
        )

---

# src/gps_density/auth/service.py L26-32
class Principal:
    user_id: UUID
    email: str
    display_name: str
    role_names: tuple[str, ...]
    permission_keys: frozenset[str]
    session_id: UUID

---

# src/gps_density/roles/service.py L28-29
    def list_permissions(self) -> tuple[PermissionView, ...]:
        return self._repository.list_permissions()

---

# src/gps_density/iam/service.py L28-29
    def __init__(self, repository: IamRepository) -> None:
        self._repository = repository

---

# web/src/features/admin/admin-types.ts L88-93
export type RoleInput = {
  name: string;
  description: string;
  permission_keys: string[];
};


---

# src/gps_density/auth/schemas.py L14-19
class AuthUserResponse(BaseModel):
    id: UUID
    email: str
    display_name: str
    roles: tuple[str, ...]
    permissions: tuple[str, ...]

---

# src/gps_density/iam/repository.py L35-37
class ReadinessSnapshot:
    database_revision: str
    permissions: tuple[ReadinessPermission, ...]

---

# src/gps_density/iam/permissions.py L5-10
class PermissionDefinition:
    key: str
    title_vi: str
    description_vi: str
    module: str
    sort_order: int

---

# web/src/features/auth/types.ts L1-8
export type AuthUser = {
  id: string;
  email: string;
  display_name: string;
  roles: string[];
  permissions: string[];
};


---

# src/gps_density/roles/repository.py L37-42
class PermissionView:
    key: str
    title_vi: str
    description_vi: str
    module: str
    sort_order: int

---

# src/gps_density/iam/models.py L126-141
class RolePermission(Base):
    __tablename__ = "role_permissions"
    __table_args__ = (PrimaryKeyConstraint("role_id", "permission_key"),)

    role_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), nullable=False
    )
    permission_key: Mapped[str] = mapped_column(
        String(100),
        ForeignKey("permissions.key", ondelete="RESTRICT"),
        nullable=False,
    )
    assigned_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

---

# src/gps_density/roles/repository.py L81-86
    def list_permissions(self) -> tuple[PermissionView, ...]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(Permission).order_by(Permission.sort_order, Permission.key)
            ).all()
            return tuple(self._permission_view(row) for row in rows)

---

# src/gps_density/accounts/router.py L108-130
    def list_role_options(
        principal: Annotated[
            Principal,
            Depends(
                require_any_permission(
                    "accounts.view",
                    "accounts.roles.assign",
                )
            ),
        ],
    ) -> AccountRoleOptionListResponse:
        items = account_service.list_role_options()
        return AccountRoleOptionListResponse(
            items=tuple(
                AccountRoleResponse(
                    id=item.id,
                    name=item.name,
                    is_system=item.is_system,
                )
                for item in items
            ),
            total=len(items),
        )

---

# src/gps_density/roles/repository.py L88-113
    def list_roles(self) -> tuple[RoleSummary, ...]:
        with self._session_factory() as session:
            user_count = (
                select(func.count(UserRole.user_id))
                .where(UserRole.role_id == Role.id)
                .correlate(Role)
                .scalar_subquery()
            )
            permission_count = (
                select(func.count(RolePermission.permission_key))
                .where(RolePermission.role_id == Role.id)
                .correlate(Role)
                .scalar_subquery()
            )
            rows = session.execute(
                select(Role, user_count, permission_count)
                .order_by(Role.is_system.desc(), Role.normalized_name, Role.id)
            ).all()
            return tuple(
                self._role_summary(
                    role,
                    user_count=int(role_user_count or 0),
                    permission_count=int(role_permission_count or 0),
                )
                for role, role_user_count, role_permission_count in rows
            )
````


## s_3ffd4f5b1d318589 — L09

**Câu hỏi:** Which standalone IAM repository method takes only a user id and returns that user's effective permission keys, granted through their roles, as a frozenset?

**Ý gold (1):**

1. iam/repository.py IamRepository.effective_permissions: joins Permission -> RolePermission -> UserRole filtered by the user id and returns the keys as a frozenset.

**Ngữ cảnh:**

````text
# src/gps_density/iam/repository.py L119-130
    def effective_permissions(self, user_id: UUID) -> frozenset[str]:
        with self._session_factory() as session:
            keys = session.scalars(
                select(Permission.key)
                .join(
                    RolePermission,
                    RolePermission.permission_key == Permission.key,
                )
                .join(UserRole, UserRole.role_id == RolePermission.role_id)
                .where(UserRole.user_id == user_id)
            ).all()
            return frozenset(keys)

---

# src/gps_density/iam/repository.py L45-124
class IamRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def find_user_by_email(self, normalized_email: str) -> User | None:
        with self._session_factory() as session:
            return session.scalar(
                select(User).where(User.normalized_email == normalized_email)
            )

    def create_system_admin(
        self,
        *,
        email: str,
        normalized_email: str,
        display_name: str,
        password_hash: str,
        now: datetime,
    ) -> User:
        with self._session_factory.begin() as session:
            role = session.scalar(
                select(Role)
                .where(Role.id == SYSTEM_ADMIN_ROLE_ID)
                .with_for_update()
            )
            if role is None:
                raise RuntimeError("System Administrator role is missing")

            existing_admin_id = session.scalar(
                select(User.id)
                .join(UserRole, UserRole.user_id == User.id)
                .where(UserRole.role_id == SYSTEM_ADMIN_ROLE_ID)
                .limit(1)
            )
            if existing_admin_id is not None:
                raise SystemAdminAlreadyExists()

            user = User(
                email=email,
                normalized_email=normalized_email,
                display_name=display_name,
                password_hash=password_hash,
                status=UserStatus.ACTIVE,
                activated_at=now,
                created_at=now,
                updated_at=now,
            )
            session.add(user)
            session.flush()
            session.add(
                UserRole(
                    user_id=user.id,
                    role_id=role.id,
                    assigned_at=now,
                )
            )
            session.add(
                SecurityAuditEvent(
                    actor_user_id=None,
                    action="system_admin.bootstrap",
                    target_type="user",
                    target_id=str(user.id),
                    result="success",
                    request_id=None,
                    ip_address=None,
                    changes_json=sanitize_audit_changes(
                        {"email": normalized_email}
                    ),
                    created_at=now,
                )
            )
            session.flush()
            return user

    def effective_permissions(self, user_id: UUID) -> frozenset[str]:
        with self._session_factory() as session:
            keys = session.scalars(
                select(Permission.key)
                .join(
                    RolePermission,

---

# src/gps_density/iam/permissions.py L192-193
def permission_keys() -> tuple[str, ...]:
    return tuple(item.key for item in PERMISSIONS)

---

# src/gps_density/iam/service.py L17-24
class SystemAdminAccount:
    id: UUID
    email: str
    normalized_email: str
    display_name: str
    status: UserStatus
    role_name: str
    permission_keys: frozenset[str]

---

# src/gps_density/auth/repository.py L26-32
class IdentityRecord:
    user_id: UUID
    email: str
    display_name: str
    role_names: tuple[str, ...]
    permission_keys: frozenset[str]
    session_id: UUID

---

# src/gps_density/iam/service.py L28-29
    def __init__(self, repository: IamRepository) -> None:
        self._repository = repository

---

# src/gps_density/auth/repository.py L335-364
    def _identity_record(
        self, session: Session, user: User, session_id: UUID
    ) -> IdentityRecord:
        role_names = tuple(
            session.scalars(
                select(Role.name)
                .join(UserRole, UserRole.role_id == Role.id)
                .where(UserRole.user_id == user.id)
                .order_by(Role.normalized_name)
            ).all()
        )
        permission_keys = frozenset(
            session.scalars(
                select(Permission.key)
                .join(
                    RolePermission,
                    RolePermission.permission_key == Permission.key,
                )
                .join(UserRole, UserRole.role_id == RolePermission.role_id)
                .where(UserRole.user_id == user.id)
            ).all()
        )
        return IdentityRecord(
            user_id=user.id,
            email=user.email,
            display_name=user.display_name,
            role_names=role_names,
            permission_keys=permission_keys,
            session_id=session_id,
        )

---

# src/gps_density/iam/models.py L126-141
class RolePermission(Base):
    __tablename__ = "role_permissions"
    __table_args__ = (PrimaryKeyConstraint("role_id", "permission_key"),)

    role_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), nullable=False
    )
    permission_key: Mapped[str] = mapped_column(
        String(100),
        ForeignKey("permissions.key", ondelete="RESTRICT"),
        nullable=False,
    )
    assigned_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

---

# src/gps_density/api/dependencies.py L42-61
def require_any_permission(*required_keys: str):
    if not required_keys:
        raise ValueError("At least one permission key is required")
    known_keys = set(permission_keys())
    for permission_key in required_keys:
        if permission_key not in known_keys:
            raise ValueError(f"Unknown permission key: {permission_key}")

    def dependency(
        principal: Annotated[Principal, Depends(current_principal)],
    ) -> Principal:
        if not set(required_keys).intersection(principal.permission_keys):
            raise ApiError(
                403,
                "PERMISSION_DENIED",
                "Bạn không có quyền thực hiện chức năng này.",
            )
        return principal

    return dependency

---

# src/gps_density/api/dependencies.py L24-39
def require_permission(permission_key: str):
    if permission_key not in permission_keys():
        raise ValueError(f"Unknown permission key: {permission_key}")

    def dependency(
        principal: Annotated[Principal, Depends(current_principal)],
    ) -> Principal:
        if permission_key not in principal.permission_keys:
            raise ApiError(
                403,
                "PERMISSION_DENIED",
                "Bạn không có quyền thực hiện chức năng này.",
            )
        return principal

    return dependency

---

# src/gps_density/iam/models.py L94-107
class Permission(Base):
    __tablename__ = "permissions"
    __table_args__ = (
        UniqueConstraint("sort_order", name="uq_permissions_sort_order"),
        Index("ix_permissions_module_sort", "module", "sort_order"),
    )

    key: Mapped[str] = mapped_column(String(100), primary_key=True)
    title_vi: Mapped[str] = mapped_column(String(200), nullable=False)
    description_vi: Mapped[str] = mapped_column(Text, nullable=False)
    module: Mapped[str] = mapped_column(String(100), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False)
    catalog_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

---

# src/gps_density/iam/models.py L110-123
class UserRole(Base):
    __tablename__ = "user_roles"
    __table_args__ = (PrimaryKeyConstraint("user_id", "role_id"),)

    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    role_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False
    )
    assigned_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

---

# src/gps_density/iam/repository.py L132-153
    def readiness_snapshot(self) -> ReadinessSnapshot:
        with self._session_factory() as session:
            session.execute(text("SELECT 1")).scalar_one()
            database_revision = session.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
            permissions = tuple(
                ReadinessPermission(*row)
                for row in session.execute(
                    select(
                        Permission.key,
                        Permission.title_vi,
                        Permission.description_vi,
                        Permission.module,
                        Permission.sort_order,
                    ).order_by(Permission.sort_order, Permission.key)
                ).all()
            )
        return ReadinessSnapshot(
            database_revision=database_revision,
            permissions=permissions,
        )

---

# src/gps_density/auth/service.py L185-193
    def _principal(identity: IdentityRecord) -> Principal:
        return Principal(
            user_id=identity.user_id,
            email=identity.email,
            display_name=identity.display_name,
            role_names=identity.role_names,
            permission_keys=identity.permission_keys,
            session_id=identity.session_id,
        )

---

# src/gps_density/iam/types.py L4-7
class UserStatus(StrEnum):
    PENDING_ACTIVATION = "pending_activation"
    ACTIVE = "active"
    DISABLED = "disabled"

---

# src/gps_density/iam/service.py L31-58
    def create(
        self,
        email: str,
        password: str,
        display_name: str = DEFAULT_SYSTEM_ADMIN_DISPLAY_NAME,
    ) -> SystemAdminAccount:
        normalized_email = normalize_email(email)
        normalized_display_name = display_name.strip()
        if not normalized_display_name:
            raise ValueError("Display name is required")

        password_hash = hash_password(password)
        user = self._repository.create_system_admin(
            email=email.strip(),
            normalized_email=normalized_email,
            display_name=normalized_display_name,
            password_hash=password_hash,
            now=datetime.now(timezone.utc),
        )
        return SystemAdminAccount(
            id=user.id,
            email=user.email,
            normalized_email=user.normalized_email,
            display_name=user.display_name,
            status=user.status,
            role_name=SYSTEM_ADMIN_ROLE_NAME,
            permission_keys=self._repository.effective_permissions(user.id),
        )

---

# src/gps_density/iam/repository.py L26-31
class ReadinessPermission:
    key: str
    title_vi: str
    description_vi: str
    module: str
    sort_order: int

---

# src/gps_density/cli.py L495-498
def _create_system_admin_service() -> tuple[SystemAdminBootstrapService, Engine]:
    engine = create_database_engine(_load_database_url())
    repository = IamRepository(create_session_factory(engine))
    return SystemAdminBootstrapService(repository), engine

---

# src/gps_density/iam/repository.py L35-37
class ReadinessSnapshot:
    database_revision: str
    permissions: tuple[ReadinessPermission, ...]
````
