# Phiếu bằng chứng đủ — bản đọc
Cùng mã dòng với tệp CSV. Chỉ điền điểm vào CSV. Rubric: docs/rubric-bang-chung-du.md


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


## s_de065e60ab74f5cb — H01

**Câu hỏi:** What happens when a refresh token that has already been rotated is presented again?

**Ý gold (2):**

1. Reuse detection: rotate_refresh sees a non-ACTIVE token, revokes the whole session family (_revoke_family), writes an auth.refresh.reuse audit event and returns 'reused'
2. AuthService.refresh raises AUTH_REFRESH_REUSED (401).

**Ngữ cảnh:**

````text
# src/gps_density/auth/repository.py L187-266
    def rotate_refresh(
        self,
        old_token_hash: str,
        *,
        new_access_token_hash: str,
        new_refresh_token_hash: str,
        now: datetime,
        access_ttl_seconds: int,
        refresh_idle_ttl_seconds: int,
    ) -> RotationResult:
        result = RotationResult("invalid")
        with self._session_factory.begin() as session:
            old_token = session.scalar(
                select(AuthRefreshToken)
                .where(AuthRefreshToken.token_hash == old_token_hash)
                .with_for_update()
            )
            if old_token is None:
                return result

            auth_session = session.scalar(
                select(AuthSession)
                .where(AuthSession.id == old_token.session_id)
                .with_for_update()
            )
            if auth_session is None:
                return result

            if old_token.status is not RefreshTokenStatus.ACTIVE:
                self._revoke_family(session, auth_session, now=now)
                session.add(
                    SecurityAuditEvent(
                        actor_user_id=auth_session.user_id,
                        action="auth.refresh.reuse",
                        target_type="auth_session",
                        target_id=str(auth_session.id),
                        result="blocked",
                        request_id=None,
                        ip_address=auth_session.ip_address,
                        changes_json=sanitize_audit_changes(
                            {"reason": "refresh_token_reuse"}
                        ),
                        created_at=now,
                    )
                )
                result = RotationResult("reused")
            elif (
                old_token.expires_at <= now
                or auth_session.idle_expires_at <= now
                or auth_session.absolute_expires_at <= now
            ):
                self._revoke_family(session, auth_session, now=now)
                result = RotationResult("expired")
            elif auth_session.revoked_at is not None:
                self._revoke_family(session, auth_session, now=now)
                result = RotationResult("invalid")
            else:
                user = session.get(User, auth_session.user_id)
                if user is None or user.status is not UserStatus.ACTIVE:
                    self._revoke_family(session, auth_session, now=now)
                    result = RotationResult("invalid")
                else:
                    refresh_expires_at = min(
                        now + timedelta(seconds=refresh_idle_ttl_seconds),
                        auth_session.absolute_expires_at,
                    )
                    access_expires_at = min(
                        now + timedelta(seconds=access_ttl_seconds),
                        refresh_expires_at,
                    )
                    new_refresh_token = AuthRefreshToken(
                        id=uuid4(),
                        session_id=auth_session.id,
                        token_hash=new_refresh_token_hash,
                        status=RefreshTokenStatus.ACTIVE,
                        expires_at=refresh_expires_at,
                        consumed_at=None,
                        revoked_at=None,
                        replaced_by_id=None,
                        created_at=now,

---

# src/gps_density/auth/service.py L128-164
    def refresh(self, refresh_token: str) -> TokenPair:
        now = self._clock()
        new_access_token = generate_opaque_token()
        new_refresh_token = generate_opaque_token()
        result = self._repository.rotate_refresh(
            self._token_hash(refresh_token),
            new_access_token_hash=self._token_hash(new_access_token),
            new_refresh_token_hash=self._token_hash(new_refresh_token),
            now=now,
            access_ttl_seconds=self._settings.access_ttl_seconds,
            refresh_idle_ttl_seconds=self._settings.refresh_idle_ttl_seconds,
        )
        if result.status == "reused":
            raise AuthFailure(
                "AUTH_REFRESH_REUSED",
                "Refresh token đã được sử dụng lại; phiên đăng nhập đã bị thu hồi.",
                401,
            )
        if result.status == "expired":
            raise AuthFailure(
                "AUTH_REFRESH_EXPIRED",
                "Phiên đăng nhập đã hết hạn.",
                401,
            )
        if result.status != "rotated" or result.session is None:
            raise AuthFailure(
                "AUTH_REFRESH_INVALID",
                "Refresh token không hợp lệ.",
                401,
            )
        return TokenPair(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            access_expires_at=result.session.access_expires_at,
            refresh_expires_at=result.session.refresh_expires_at,
            principal=self._principal(result.session.identity),
        )

---

# src/gps_density/auth/repository.py L43-45
class RotationResult:
    status: Literal["rotated", "invalid", "expired", "reused"]
    session: SessionRecord | None = None

---

# src/gps_density/auth/router.py L51-67
    def refresh(
        request: Request,
        response: Response,
        refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE),
    ) -> AuthResponse:
        if not refresh_token:
            raise ApiError(401, "AUTH_REFRESH_INVALID", "Refresh token không hợp lệ.")
        pair = _run_auth_operation(
            lambda: _auth_service(request).refresh(refresh_token)
        )
        _set_auth_cookies(
            response,
            pair,
            settings,
            csrf_token=request.cookies.get(CSRF_COOKIE),
        )
        return _auth_response(pair)

---

# src/gps_density/auth/types.py L4-7
class RefreshTokenStatus(StrEnum):
    ACTIVE = "active"
    CONSUMED = "consumed"
    REVOKED = "revoked"

---

# web/src/lib/api-client.ts L144-155
async function performRefresh(): Promise<boolean> {
  try {
    const response = await send(REFRESH_PATH, { method: "POST" });
    if (response.status === 401) {
      clearCsrfToken();
    }
    return response.ok;
  } catch {
    return false;
  }
}


---

# src/gps_density/auth/service.py L36-41
class TokenPair:
    access_token: str
    refresh_token: str
    access_expires_at: datetime
    refresh_expires_at: datetime
    principal: Principal

---

# web/src/features/auth/auth-api.ts L25-28
export function refresh() {
  return apiRequest<AuthResponse>(`${AUTH_ROOT}/refresh`, { method: "POST" });
}


---

# src/gps_density/auth/models.py L77-105
class AuthRefreshToken(Base):
    __tablename__ = "auth_refresh_tokens"
    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_auth_refresh_tokens_token_hash"),
        CheckConstraint("expires_at > created_at", name="ck_refresh_token_expiry"),
        Index("ix_auth_refresh_tokens_lookup", "token_hash", "status"),
        Index("ix_auth_refresh_tokens_session", "session_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    session_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("auth_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[RefreshTokenStatus] = mapped_column(
        REFRESH_TOKEN_STATUS_TYPE, nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    replaced_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("auth_refresh_tokens.id", ondelete="SET NULL"),
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

---

# web/src/lib/api-client.ts L135-143
async function refreshSession(): Promise<boolean> {
  if (!refreshInFlight) {
    refreshInFlight = performRefresh().finally(() => {
      refreshInFlight = null;
    });
  }
  return refreshInFlight;
}


---

# src/gps_density/auth/repository.py L290-308
    def logout(self, access_token_hash: str, *, now: datetime) -> None:
        with self._session_factory.begin() as session:
            auth_session = session.scalar(
                select(AuthSession)
                .where(AuthSession.access_token_hash == access_token_hash)
                .with_for_update()
            )
            if auth_session is None:
                return
            if auth_session.revoked_at is None:
                auth_session.revoked_at = now
            session.execute(
                update(AuthRefreshToken)
                .where(
                    AuthRefreshToken.session_id == auth_session.id,
                    AuthRefreshToken.status == RefreshTokenStatus.ACTIVE,
                )
                .values(status=RefreshTokenStatus.REVOKED, revoked_at=now)
            )

---

# src/gps_density/accounts/repository.py L669-685
    def _revoke_other_activation_tokens(
        session: Session,
        user_id: UUID,
        used_token_id: UUID,
        *,
        now: datetime,
    ) -> None:
        session.execute(
            update(AccountActivationToken)
            .where(
                AccountActivationToken.user_id == user_id,
                AccountActivationToken.id != used_token_id,
                AccountActivationToken.used_at.is_(None),
                AccountActivationToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )

---

# src/gps_density/accounts/service.py L124-133
    def activate(self, *, raw_token: str) -> None:
        if not raw_token:
            raise AccountFailure(
                "ACCOUNT_ACTIVATION_INVALID",
                "Liên kết kích hoạt không hợp lệ hoặc đã hết hạn.",
            )
        self._repository.activate_by_token(
            token_hash=hash_token(raw_token, self._token_pepper),
            now=self._now(),
        )

---

# src/gps_density/operations/router.py L293-313
    def request_map_refresh(
        payload: MapRefreshRequest,
        request: Request,
        idempotency_key: Annotated[str, Depends(_idempotency_key)],
        principal: Annotated[
            Principal,
            Depends(require_permission("operations.map_refresh.execute")),
        ],
    ) -> MapRefreshCommandResponse:
        state = _run_command(
            lambda: command_service.request_map_refresh(
                actor=_actor(principal),
                request_id=_request_id(request),
                idempotency_key=idempotency_key,
                scope=payload.scope,
                vehicle_ids=payload.vehicle_ids,
                from_date=payload.from_date,
                to_date=payload.to_date,
            )
        )
        return MapRefreshCommandResponse.model_validate(state)

---

# src/gps_density/operations/repository.py L151-157
class ClaimedMapRefresh:
    id: int
    vehicle_id: int
    gps_date: date
    source_revision: int
    attempt_number: int
    worker_instance_id: str

---

# src/gps_density/auth/schemas.py L31-32
class CsrfTokenResponse(BaseModel):
    csrf_token: str

---

# src/gps_density/operations/queries.py L851-858
def _freshness(gps_age_seconds: int | None) -> str:
    if gps_age_seconds is None:
        return "unknown"
    if gps_age_seconds <= 120:
        return "fresh"
    if gps_age_seconds <= 300:
        return "warning"
    return "stale"

---

# web/src/features/operations/operations-types.ts L254-255
export type MapRefreshInput = ScopeInput;


---

# src/gps_density/operations/types.py L41-44
class MapRefreshStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    RETRY = "retry"
````


## s_17d0fdbdb18ada37 — L08

**Câu hỏi:** In the Eupfin backfill module (not the background operations runtime), which repository method puts every running backfill job whose worker lease has expired back into retry, with no attempt limit?

**Ý gold (2):**

1. eupfin/repository.py EupfinRepository.recover_expired_jobs: a bulk UPDATE sets RUNNING jobs with lease_expires_at <= now to RETRY with next_retry_at=now, lease cleared and last_error 'Worker lease expired'
2. returns the row count.

**Ngữ cảnh:**

````text
# src/gps_density/eupfin/repository.py L316-333
    def recover_expired_jobs(self, now: datetime) -> int:
        with self._session_factory.begin() as session:
            result = session.execute(
                update(BackfillJob)
                .where(
                    BackfillJob.status == JobStatus.RUNNING,
                    BackfillJob.lease_expires_at.is_not(None),
                    BackfillJob.lease_expires_at <= now,
                )
                .values(
                    status=JobStatus.RETRY,
                    next_retry_at=now,
                    lease_expires_at=None,
                    last_error="Worker lease expired",
                    updated_at=now,
                )
            )
            return int(result.rowcount or 0)

---

# src/gps_density/eupfin/worker.py L29-108
class BackfillWorker:
    def __init__(
        self,
        repository_factory: Callable[[], EupfinRepository],
        client: EupfinClient,
        *,
        lease_minutes: int,
        request_delay_seconds: float,
        now: Callable[[], datetime],
        sleep: Callable[[float], None] = system_sleep,
    ) -> None:
        if lease_minutes <= 0:
            raise ValueError("lease_minutes must be greater than zero")
        if request_delay_seconds < 0:
            raise ValueError("request_delay_seconds must be zero or greater")
        self._repository_factory = repository_factory
        self._client = client
        self._lease_minutes = lease_minutes
        self._request_delay_seconds = request_delay_seconds
        self._now = now
        self._sleep = sleep

    def run(self, run_id: int) -> WorkerResult:
        repository = self._repository_factory()
        completed_jobs = 0
        failed_jobs = 0
        points_received_total = 0
        points_upserted_total = 0

        while True:
            claimed = repository.claim_next_job(
                run_id, self._now(), self._lease_minutes
            )
            if claimed is None:
                retry_at = repository.earliest_retry_at(run_id)
                if retry_at is None:
                    break
                wait_seconds = (retry_at - self._now()).total_seconds()
                if wait_seconds > 0:
                    self._sleep(wait_seconds)
                continue

            try:
                history = self._client.get_history(
                    claimed.plate_number,
                    claimed.window_start,
                    claimed.window_end,
                )
                if history.vehicle_no != claimed.plate_number:
                    raise JobEupfinError(
                        "History vehicle does not match the claimed job"
                    )
                fetched_at = self._now()
                rows = tuple(
                    normalize_point(claimed.vehicle_id, point, fetched_at)
                    for point in history.points
                )
                points_received = len(history.points)
                points_upserted = repository.complete_job_with_points(
                    claimed.id,
                    rows,
                    points_received=points_received,
                    finished_at=self._now(),
                )
                completed_jobs += 1
                points_received_total += points_received
                points_upserted_total += points_upserted
            except FatalEupfinError:
                raise
            except RetryableEupfinError as error:
                attempt_index = claimed.attempts_in_run - 1
                if attempt_index < len(RETRY_DELAYS_SECONDS):
                    retry_delay = RETRY_DELAYS_SECONDS[attempt_index]
                    repository.schedule_retry(
                        claimed.id,
                        str(error),
                        self._now() + timedelta(seconds=retry_delay),
                    )
                else:
                    repository.fail_job(claimed.id, str(error), self._now())

---

# src/gps_density/operations/backfill_worker.py L93-125
    def __init__(
        self,
        repository: OperationsRepository,
        client: EupfinClient,
        provider_gate: ProviderGate,
        *,
        instance_id: str,
        lease_seconds: int,
        max_attempts: int,
        now: Callable[[], datetime],
        backoff_seconds: Callable[[int], float],
        lease_refresh_seconds: float | None = None,
    ) -> None:
        if lease_seconds <= 0:
            raise ValueError("lease_seconds must be greater than zero")
        if max_attempts <= 0:
            raise ValueError("max_attempts must be greater than zero")
        self._repository = repository
        self._client = client
        self._provider_gate = provider_gate
        self._instance_id = instance_id
        self._lease_seconds = lease_seconds
        self._max_attempts = max_attempts
        self._now = now
        self._backoff_seconds = backoff_seconds
        self._lease_refresh_seconds = (
            max(1.0, lease_seconds / 3)
            if lease_refresh_seconds is None
            else lease_refresh_seconds
        )
        if self._lease_refresh_seconds <= 0:
            raise ValueError("lease_refresh_seconds must be greater than zero")
        self._next_background_source = BackfillTriggerSource.RECONCILIATION

---

# src/gps_density/eupfin/repository.py L335-374
    def requeue_failed_jobs(
        self,
        run_id: int,
        vehicle_ids: Sequence[int],
        windows: Sequence[DailyWindow],
    ) -> int:
        unique_vehicle_ids = tuple(dict.fromkeys(vehicle_ids))
        unique_windows = tuple(dict.fromkeys(windows))
        if not unique_vehicle_ids or not unique_windows:
            return 0
        window_filter = or_(
            *(
                and_(
                    BackfillJob.window_start == window.start,
                    BackfillJob.window_end == window.end,
                )
                for window in unique_windows
            )
        )
        with self._session_factory.begin() as session:
            if session.get(BackfillRun, run_id) is None:
                raise ValueError(f"Unknown backfill run: {run_id}")
            result = session.execute(
                update(BackfillJob)
                .where(
                    BackfillJob.run_id == run_id,
                    BackfillJob.status == JobStatus.FAILED,
                    BackfillJob.vehicle_id.in_(unique_vehicle_ids),
                    window_filter,
                )
                .values(
                    status=JobStatus.RETRY,
                    attempts_in_run=0,
                    next_retry_at=None,
                    lease_expires_at=None,
                    finished_at=None,
                    updated_at=datetime.now(timezone.utc),
                )
            )
            return int(result.rowcount or 0)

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

# src/gps_density/operations/backfill_worker.py L235-249
    def _schedule_retry(
        self,
        job_id: int,
        attempt_number: int,
        error: str,
    ) -> None:
        now = self._now()
        delay = max(0.0, self._backoff_seconds(attempt_number))
        self._repository.retry_reconciliation_job(
            job_id,
            self._instance_id,
            error,
            now=now,
            next_retry_at=now + timedelta(seconds=delay),
        )

---

# src/gps_density/cli.py L227-256
def _run_eupfin_backfill(
    from_date: date,
    to_date: date,
    *,
    resume: bool,
    limit_vehicles: int | None,
) -> int:
    try:
        settings = load_settings()
        service = _create_backfill_service(settings)
        summary = service.run(
            from_date,
            to_date,
            resume=resume,
            limit_vehicles=limit_vehicles,
        )
    except SQLAlchemyError:
        _print_error_message("Database operation failed")
        return 1
    except (SettingsError, EupfinError, BackfillAlreadyRunning) as error:
        _print_error(error)
        return 1

    print(json.dumps(asdict(summary), ensure_ascii=False, indent=2, default=str))
    return (
        0
        if summary.status is RunStatus.COMPLETED
        and summary.failed_job_count == 0
        else 1
    )

---

# src/gps_density/eupfin/service.py L37-38
class BackfillAlreadyRunning(RuntimeError):
    pass

---

# src/gps_density/operations/backfill_worker.py L29-30
class ReconciliationLeaseLostError(RuntimeError):
    """Raised when a worker can no longer prove ownership of a job."""
````


## s_07765309ce0936bd — I07

**Câu hỏi:** If normalize_driver changes how blank driver names are handled, which map derivation code is affected?

**Ý gold (1):**

1. normalize_driver and its users in map_api/derive.py: _pair_dict and derive_vehicle_day (driver stats, driver-boundary breaks).

**Ngữ cảnh:**

````text
# src/gps_density/map_api/derive.py L31-32
def normalize_driver(value: str | None) -> str:
    return (value or "").strip()

---

# src/gps_density/eupfin/normalize.py L8-31
def normalize_point(
    vehicle_id: int, point: GpsPointPayload, fetched_at: datetime
) -> dict[str, object]:
    location = None
    if -180 <= point.longitude <= 180 and -90 <= point.latitude <= 90:
        location = f"SRID=4326;POINT({point.longitude} {point.latitude})"
    return {
        "vehicle_id": vehicle_id,
        "driver_name": point.driver_name,
        "gps_time": point.gps_time,
        "longitude": point.longitude,
        "latitude": point.latitude,
        "location": location,
        "address": point.address,
        "direction": point.direction,
        "speed_kmh": point.speed_kmh,
        "temperature_1": point.temperature_1,
        "temperature_2": point.temperature_2,
        "car_status": point.car_status,
        "instant_fuel": point.instant_fuel,
        "mile": point.mile,
        "keep_time": point.keep_time,
        "fetched_at": fetched_at,
    }

---

# src/gps_density/map_api/derive.py L203-207
    def flush_route() -> None:
        nonlocal current_part
        if current_part is not None:
            driver_stats[current_part.driver_name].parts.append(current_part)
            current_part = None

---

# src/gps_density/map_api/builder.py L111-112
def sanitize_derivation_error(error: MapDerivationError) -> str:
    return f"{type(error).__name__}: derivation rejected source data"

---

# src/gps_density/map_api/types.py L44-53
class DerivedDensity:
    vehicle_id: int
    gps_date: date
    driver_name: str
    resolution: int
    h3_index: str
    movement_pair_count: int
    estimated_distance_km: float
    first_time: datetime
    last_time: datetime

---

# src/gps_density/map_api/types.py L71-83
class DerivedSummary:
    vehicle_id: int
    gps_date: date
    driver_name: str
    clean_point_count: int
    route_part_count: int
    accepted_pair_count: int
    skipped_pair_count: int
    estimated_distance_km: float
    moving_duration_minutes: float
    stopped_duration_minutes: float
    first_time: datetime
    last_time: datetime

---

# src/gps_density/map_api/types.py L29-40
class DerivedRoute:
    vehicle_id: int
    gps_date: date
    driver_name: str
    parts: tuple[RoutePart, ...]
    start_time: datetime
    end_time: datetime
    point_count: int
    movement_pair_count: int
    distance_km: float
    duration_minutes: float
    average_speed_kmh: float

---

# src/gps_density/map_api/derive.py L171-250
def derive_vehicle_day(
    vehicle_id: int,
    gps_date: date,
    points: Sequence[SourcePoint],
) -> VehicleDayResult:
    ordered_points = tuple(sorted(points, key=lambda point: point.gps_time))
    if not ordered_points:
        return VehicleDayResult(
            vehicle_id=vehicle_id,
            gps_date=gps_date,
            routes=(),
            density=(),
            stops=(),
            summaries=(),
            accepted_pair_count=0,
            skipped_pair_count=0,
            reason_counts={},
        )

    driver_stats: dict[str, _DriverStats] = {}
    for point in ordered_points:
        driver_name = normalize_driver(point.driver_name)
        driver_stats.setdefault(driver_name, _DriverStats()).add_point(point.gps_time)

    reason_counts: Counter[str] = Counter()
    density_accumulators: dict[tuple[str, int, str], _DensityAccumulator] = {}
    stops: list[DerivedStop] = []
    current_part: _RoutePart | None = None
    current_stop: _StopAccumulator | None = None
    accepted_pair_count = 0
    skipped_pair_count = 0

    def flush_route() -> None:
        nonlocal current_part
        if current_part is not None:
            driver_stats[current_part.driver_name].parts.append(current_part)
            current_part = None

    def flush_stop() -> None:
        nonlocal current_stop
        if (
            current_stop is not None
            and current_stop.duration_seconds >= LONG_STOP_BREAK_MINUTES * 60
        ):
            stops.append(
                DerivedStop(
                    vehicle_id=vehicle_id,
                    gps_date=gps_date,
                    driver_name=current_stop.driver_name,
                    stop_sequence=len(stops) + 1,
                    longitude=current_stop.longitude_sum / current_stop.point_count,
                    latitude=current_stop.latitude_sum / current_stop.point_count,
                    start_time=current_stop.start_time,
                    end_time=current_stop.end_time,
                    duration_minutes=current_stop.duration_seconds / 60,
                    source_point_count=current_stop.point_count,
                )
            )
        current_stop = None

    previous = ordered_points[0]
    for current in ordered_points[1:]:
        previous_driver = normalize_driver(previous.driver_name)
        current_driver = normalize_driver(current.driver_name)
        current_stats = driver_stats[current_driver]

        if previous_driver != current_driver:
            flush_route()
            flush_stop()
            reason_counts["driver_boundary"] += 1
            current_stats.skipped_pair_count += 1
            skipped_pair_count += 1
            previous = current
            continue

        previous_dict = _pair_dict(vehicle_id, gps_date, previous)
        current_dict = _pair_dict(vehicle_id, gps_date, current)
        decision = classify_pair(previous_dict, current_dict)
        reason = str(decision["reason"])


---

# src/gps_density/core/security.py L26-31
def normalize_email(value: str) -> str:
    try:
        result = validate_email(value.strip(), check_deliverability=False)
    except EmailNotValidError as error:
        raise ValueError("Email không hợp lệ.") from error
    return result.normalized.casefold()

---

# src/gps_density/core/config.py L92-93
def _exact_origin(env: Mapping[str, str], name: str) -> str:
    return _normalize_origin(_required(env, name), name)

---

# src/gps_density/map_api/derive.py L119-135
class _DriverStats:
    clean_point_count: int = 0
    first_time: datetime | None = None
    last_time: datetime | None = None
    parts: list[_RoutePart] = field(default_factory=list)
    accepted_pair_count: int = 0
    skipped_pair_count: int = 0
    distance_m: float = 0.0
    moving_seconds: int = 0
    stopped_seconds: int = 0

    def add_point(self, gps_time: datetime) -> None:
        self.clean_point_count += 1
        if self.first_time is None or gps_time < self.first_time:
            self.first_time = gps_time
        if self.last_time is None or gps_time > self.last_time:
            self.last_time = gps_time

---

# src/gps_density/operations/repository.py L151-157
class ClaimedMapRefresh:
    id: int
    vehicle_id: int
    gps_date: date
    source_revision: int
    attempt_number: int
    worker_instance_id: str

---

# src/gps_density/map_api/types.py L57-67
class DerivedStop:
    vehicle_id: int
    gps_date: date
    driver_name: str
    stop_sequence: int
    longitude: float
    latitude: float
    start_time: datetime
    end_time: datetime
    duration_minutes: float
    source_point_count: int

---

# src/gps_density/operations/map_worker.py L255-258
def sanitize_map_refresh_error(error: Exception) -> str:
    if isinstance(error, MapDerivationError):
        return sanitize_derivation_error(error)
    return f"{type(error).__name__}: map refresh failed"

---

# web/src/features/dashboard/use-dashboard.ts L29-34
function normalizeError(error: unknown): ApiClientError {
  return error instanceof ApiClientError
    ? error
    : new ApiClientError(0, "NETWORK_ERROR", "Không thể kết nối tới máy chủ.");
}


---

# src/gps_density/operations/map_worker.py L52-64
class MapOutputRepository(Protocol):
    def load_source_points(
        self,
        vehicle_id: int,
        gps_date: date,
    ) -> Sequence[SourcePoint]: ...

    def replace_vehicle_day(
        self,
        result: VehicleDayResult,
        *,
        finished_at: datetime,
    ) -> None: ...

---

# web/src/features/admin/roles/use-roles.ts L15-20
function normalizeError(error: unknown): ApiClientError {
  return error instanceof ApiClientError
    ? error
    : new ApiClientError(0, "NETWORK_ERROR", "Không thể kết nối tới máy chủ.");
}


---

# src/gps_density/operations/repository.py L2067-2135
    def _dirty_map_dates(
        session: Session,
        vehicle_id: int,
        changed_dates: Sequence[date],
        now: datetime,
    ) -> None:
        if not changed_dates:
            return
        statement = insert(MapRefreshQueue).values(
            [
                {
                    "vehicle_id": vehicle_id,
                    "gps_date": gps_date,
                    "priority": 200,
                    "status": MapRefreshStatus.PENDING,
                    "source_revision": 1,
                    "built_revision": 0,
                    "attempt_count": 0,
                    "created_at": now,
                    "updated_at": now,
                }
                for gps_date in changed_dates
            ]
        )
        session.execute(
            statement.on_conflict_do_update(
                constraint="uq_map_refresh_vehicle_date",
                set_={
                    "priority": func.least(MapRefreshQueue.priority, 200),
                    "status": case(
                        (
                            MapRefreshQueue.status == MapRefreshStatus.RUNNING,
                            MapRefreshQueue.status,
                        ),
                        else_=MapRefreshStatus.PENDING,
                    ),
                    "source_revision": MapRefreshQueue.source_revision + 1,
                    "next_retry_at": case(
                        (
                            MapRefreshQueue.status == MapRefreshStatus.RUNNING,
                            MapRefreshQueue.next_retry_at,
                        ),
                        else_=None,
                    ),
                    "lease_expires_at": case(
                        (
                            MapRefreshQueue.status == MapRefreshStatus.RUNNING,
                            MapRefreshQueue.lease_expires_at,
                        ),
                        else_=None,
                    ),
                    "worker_instance_id": case(
                        (
                            MapRefreshQueue.status == MapRefreshStatus.RUNNING,
                            MapRefreshQueue.worker_instance_id,
                        ),
                        else_=None,
                    ),
                    "last_error": case(
                        (
                            MapRefreshQueue.status == MapRefreshStatus.RUNNING,
                            MapRefreshQueue.last_error,
                        ),
                        else_=None,
                    ),
                    "updated_at": now,
                },
            )
        )

---

# web/src/features/admin/accounts/use-accounts.ts L28-33
function normalizeError(error: unknown): ApiClientError {
  return error instanceof ApiClientError
    ? error
    : new ApiClientError(0, "NETWORK_ERROR", "Không thể kết nối tới máy chủ.");
}


---

# web/src/features/dashboard/dashboard-types.ts L72-79
export type AttentionVehicle = {
  vehicle_id: number;
  plate_number: string;
  reason: AttentionReason;
  sync_status: "idle" | "due" | "running" | "retry" | "paused";
  sync_age_seconds: number | null;
  gps_age_seconds: number | null;
};

---

# src/gps_density/map_api/builder.py L39-39
    def recover_expired(self, now: datetime) -> int: ...

---

# web/src/features/dashboard/dashboard-types.ts L2-3
export type AttentionReason = "retry" | "without_gps" | "stale" | "due";


---

# src/gps_density/map_api/derive.py L27-28
class MapDerivationError(ValueError):
    """Raised when source data cannot be safely derived."""
````


## s_02180293c0f9725b — T08

**Câu hỏi:** Trace how the dashboard endpoint builds its list of vehicles that need attention.

**Ý gold (4):**

1. create_dashboard_router.dashboard
2. → DashboardQueries.snapshot
3. → DashboardQueries._attention_vehicles
4. → attention_reason per vehicle, sorted by ATTENTION_PRIORITY.

**Ngữ cảnh:**

````text
# web/src/features/dashboard/dashboard-tables.tsx L27-97
export function DashboardTables({ snapshot }: { snapshot: DashboardSnapshot }) {
  return (
    <div className="dashboard-columns dashboard-tables">
      <section className="dashboard-section" aria-labelledby="attention-title">
        <h2 id="attention-title">Xe cần chú ý</h2>
        <div className="dashboard-table-scroll">
          <table className="data-table dashboard-table" aria-label="Xe cần chú ý">
            <thead>
              <tr>
                <th scope="col">Biển số</th>
                <th scope="col">Lý do</th>
                <th scope="col">Trạng thái</th>
                <th scope="col">Tuổi đồng bộ</th>
                <th scope="col">Tuổi GPS</th>
              </tr>
            </thead>
            <tbody>
              {snapshot.attention_vehicles.length > 0 ? (
                snapshot.attention_vehicles.map((vehicle) => (
                  <tr key={vehicle.vehicle_id}>
                    <td data-label="Biển số"><strong>{vehicle.plate_number}</strong></td>
                    <td data-label="Lý do">
                      <span className="dashboard-badge" data-tone={vehicle.reason}>
                        {REASON_LABELS[vehicle.reason]}
                      </span>
                    </td>
                    <td data-label="Trạng thái">{vehicle.sync_status}</td>
                    <td data-label="Tuổi đồng bộ">{formatDuration(vehicle.sync_age_seconds)}</td>
                    <td data-label="Tuổi GPS">{formatDuration(vehicle.gps_age_seconds)}</td>
                  </tr>
                ))
              ) : (
                <tr><td colSpan={5}>Không có xe cần chú ý</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <section className="dashboard-section" aria-labelledby="errors-title">
        <h2 id="errors-title">Lỗi gần đây</h2>
        <div className="dashboard-table-scroll">
          <table className="data-table dashboard-table" aria-label="Lỗi gần đây">
            <thead>
              <tr>
                <th scope="col">Nguồn</th>
                <th scope="col">Đối tượng</th>
                <th scope="col">Thời gian</th>
                <th scope="col">Thông báo</th>
              </tr>
            </thead>
            <tbody>
              {snapshot.recent_errors.length > 0 ? (
                snapshot.recent_errors.map((error, index) => (
                  <tr key={`${error.source}-${error.entity_id ?? "none"}-${error.occurred_at}-${index}`}>
                    <td data-label="Nguồn">{ERROR_SOURCE_LABELS[error.source]}</td>
                    <td data-label="Đối tượng">{error.entity_id ?? "-"}</td>
                    <td data-label="Thời gian">{formatDateTime(error.occurred_at)}</td>
                    <td data-label="Thông báo" className="dashboard-error-message">{error.message}</td>
                  </tr>
                ))
              ) : (
                <tr><td colSpan={4}>Không có lỗi gần đây</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

---

# web/src/features/dashboard/dashboard-types.ts L72-79
export type AttentionVehicle = {
  vehicle_id: number;
  plate_number: string;
  reason: AttentionReason;
  sync_status: "idle" | "due" | "running" | "retry" | "paused";
  sync_age_seconds: number | null;
  gps_age_seconds: number | null;
};

---

# src/gps_density/dashboard/queries.py L325-351
    def _attention_vehicles(
        vehicles: list[dict[str, Any]],
        *,
        stale_after_seconds: int,
        limit: int,
    ) -> list[dict[str, object]]:
        items: list[dict[str, object]] = []
        for vehicle in vehicles:
            reason = attention_reason(
                vehicle["sync_status"],
                vehicle["sync_age_seconds"],
                vehicle["gps_age_seconds"],
                stale_after_seconds=stale_after_seconds,
            )
            if reason is None:
                continue
            items.append({**vehicle, "reason": reason})

        items.sort(
            key=lambda item: (
                ATTENTION_PRIORITY[item["reason"]],  # type: ignore[index]
                0 if item["gps_age_seconds"] is None else 1,
                -(item["gps_age_seconds"] or 0),  # type: ignore[operator]
                item["plate_number"],
            )
        )
        return items[:limit]

---

# src/gps_density/operations/router.py L117-128
    def vehicles(
        search: str | None = Query(None, max_length=100),
        active: bool | None = Query(None),
        limit: int = Query(50, ge=1, le=200),
        offset: int = Query(0, ge=0),
    ) -> object:
        return queries.list_vehicles(
            search=search,
            active=active,
            limit=limit,
            offset=offset,
        )

---

# web/src/features/dashboard/dashboard-types.ts L2-3
export type AttentionReason = "retry" | "without_gps" | "stale" | "due";


---

# web/src/features/dashboard/dashboard-summary.tsx L35-114
export function DashboardSummary({ snapshot }: { snapshot: DashboardSnapshot }) {
  const vehicleMetrics: Metric[] = [
    { label: "Xe hoạt động", value: formatNumber(snapshot.vehicles.active) },
    { label: "Đến hạn", value: formatNumber(snapshot.vehicles.due) },
    { label: "Đang lấy", value: formatNumber(snapshot.vehicles.running) },
    {
      label: "Cần thử lại",
      value: formatNumber(snapshot.vehicles.retry),
      tone: snapshot.vehicles.retry > 0 ? "warning" : "neutral",
    },
    {
      label: "Dữ liệu cũ",
      value: formatNumber(snapshot.vehicles.stale),
      tone: snapshot.vehicles.stale > 0 ? "warning" : "neutral",
    },
    {
      label: "Chưa có GPS",
      value: formatNumber(snapshot.vehicles.without_gps),
      tone: snapshot.vehicles.without_gps > 0 ? "warning" : "neutral",
    },
  ];
  const runtimeMetrics: Metric[] = [
    {
      label: "Worker online",
      value: formatNumber(snapshot.workers.online),
      tone: snapshot.workers.online > 0 ? "healthy" : "critical",
    },
    {
      label: "Worker offline",
      value: formatNumber(snapshot.workers.offline),
      tone: snapshot.workers.offline > 0 ? "warning" : "neutral",
    },
    { label: "Hàng đợi live", value: formatNumber(snapshot.queues.live) },
    { label: "Hàng đợi backfill", value: formatNumber(snapshot.queues.backfill) },
    { label: "Hàng đợi bản đồ", value: formatNumber(snapshot.queues.map) },
  ];
  const latencyMetrics: Metric[] = [
    {
      label: "Đồng bộ p50",
      value: formatPercentile(snapshot.latency.sync_age_p50_seconds),
    },
    {
      label: "Đồng bộ p95",
      value: formatPercentile(snapshot.latency.sync_age_p95_seconds),
    },
    {
      label: "GPS p50",
      value: formatPercentile(snapshot.latency.gps_age_p50_seconds),
    },
    {
      label: "GPS p95",
      value: formatPercentile(snapshot.latency.gps_age_p95_seconds),
    },
  ];
  const run = snapshot.active_run;
  const progress = run
    ? `${run.progress_percent}% (${run.completed_job_count + run.failed_job_count}/${run.job_count})`
    : "Không có run đang chạy";
  const runMetrics: Metric[] = [
    { label: "Tiến độ backfill", value: progress },
    { label: "ETA", value: run ? formatDuration(run.eta_seconds) : "-" },
    { label: "Điểm đã nhận", value: run ? formatNumber(run.points_received) : "-" },
    {
      label: "Backlog bản đồ",
      value: formatNumber(snapshot.map.backlog_vehicle_days),
      tone: snapshot.map.backlog_vehicle_days > 0 ? "warning" : "neutral",
    },
    {
      label: "Ngày chờ lâu nhất",
      value: formatDate(snapshot.map.oldest_pending_date),
    },
  ];

  return (
    <div className="dashboard-summary">
      <section className="dashboard-section" aria-labelledby="dashboard-vehicles-title">
        <h2 id="dashboard-vehicles-title">Đội xe</h2>
        <MetricTiles items={vehicleMetrics} />
      </section>
      <section className="dashboard-section" aria-labelledby="dashboard-runtime-title">

---

# src/gps_density/operations/queries.py L577-624
    def list_vehicles(
        self,
        *,
        search: str | None,
        active: bool | None,
        limit: int,
        offset: int,
    ) -> Page[VehicleSummary]:
        _validate_page(limit, offset)
        conditions = []
        normalized_search = search.strip() if search is not None else ""
        if normalized_search:
            escaped = _escape_like(normalized_search)
            conditions.append(
                Vehicle.plate_number.ilike(f"%{escaped}%", escape="\\")
            )
        if active is not None:
            conditions.append(Vehicle.is_active == active)

        with self._session_factory.begin() as session:
            self._set_statement_timeout(session)
            total = session.scalar(
                select(func.count()).select_from(Vehicle).where(*conditions)
            )
            rows = session.scalars(
                select(Vehicle)
                .where(*conditions)
                .order_by(Vehicle.plate_number, Vehicle.id)
                .limit(limit)
                .offset(offset)
            ).all()
        return Page(
            items=tuple(
                VehicleSummary(
                    id=row.id,
                    plate_number=row.plate_number,
                    is_active=row.is_active,
                    has_camera=row.has_camera,
                    camera_channels=tuple(row.camera_channels),
                    first_seen_at=row.first_seen_at.isoformat(),
                    last_seen_at=row.last_seen_at.isoformat(),
                )
                for row in rows
            ),
            total=int(total or 0),
            limit=limit,
            offset=offset,
        )

---

# web/src/features/dashboard/dashboard-types.ts L4-32
export type DashboardSnapshot = {
  generated_at: string;
  automation: { enabled: boolean; status: HealthStatus };
  vehicles: {
    active: number;
    due: number;
    running: number;
    retry: number;
    stale: number;
    without_gps: number;
  };
  workers: {
    online: number;
    offline: number;
    items: DashboardWorker[];
  };
  queues: { live: number; backfill: number; map: number };
  latency: {
    sync_age_p50_seconds: number | null;
    sync_age_p95_seconds: number | null;
    gps_age_p50_seconds: number | null;
    gps_age_p95_seconds: number | null;
  };
  active_run: DashboardRun | null;
  map: { backlog_vehicle_days: number; oldest_pending_date: string | null };
  recent_errors: DashboardError[];
  attention_vehicles: AttentionVehicle[];
};


---

# web/src/features/operations/operations-api.ts L53-65
export function buildVehiclesPath(filters: VehicleFilters): string {
  const query = new URLSearchParams();
  const search = filters.search.trim();
  if (search) {
    query.set("search", search);
  }
  if (filters.active !== null) {
    query.set("active", String(filters.active));
  }
  appendPagination(query, filters);
  return `${OPERATIONS_ROOT}/vehicles?${query.toString()}`;
}


---

# web/src/features/dashboard/dashboard-types.ts L60-71
export type DashboardError = {
  source:
    | "worker"
    | "vehicle_sync"
    | "backfill_run"
    | "backfill_job"
    | "map_refresh";
  entity_id: string | null;
  occurred_at: string;
  message: string;
};


---

# web/src/features/dashboard/dashboard-types.ts L44-59
export type DashboardRun = {
  id: number;
  requested_from_date: string;
  requested_to_date: string;
  status: "running";
  vehicle_count: number;
  job_count: number;
  completed_job_count: number;
  failed_job_count: number;
  points_received: number;
  points_upserted: number;
  started_at: string;
  progress_percent: number;
  eta_seconds: number | null;
};


---

# src/gps_density/operations/router.py L106-107
    def live_vehicles() -> dict[str, object]:
        return queries.live_vehicles()
````


## s_be6b95e47488adfe — H04

**Câu hỏi:** How is the estimated remaining time of a running backfill computed for the dashboard?

**Ý gold (4):**

1. DashboardQueries._active_run takes the most recently started BackfillRun with status RUNNING, computes elapsed = whole seconds since run.started_at (clamped to >= 0), and calls estimate_eta_seconds(elapsed, completed_jobs=run.completed_job_count, total_jobs=run.job_count).
2. estimate_eta_seconds sets remaining = max(total - completed, 0) and returns None if elapsed < 0, completed <= 0, or remaining == 0
3. otherwise round(elapsed / completed * remaining).
4. Failed jobs count toward progress_percent but not toward the ETA's completed count.

**Ngữ cảnh:**

````text
# src/gps_density/dashboard/policy.py L32-41
def estimate_eta_seconds(
    elapsed_seconds: int,
    *,
    completed_jobs: int,
    total_jobs: int,
) -> int | None:
    remaining_jobs = max(total_jobs - completed_jobs, 0)
    if elapsed_seconds < 0 or completed_jobs <= 0 or remaining_jobs == 0:
        return None
    return round(elapsed_seconds / completed_jobs * remaining_jobs)

---

# src/gps_density/dashboard/queries.py L191-222
    def _active_run(session: Session, now: datetime) -> dict[str, object] | None:
        run = session.scalars(
            select(BackfillRun)
            .where(BackfillRun.status == RunStatus.RUNNING)
            .order_by(BackfillRun.started_at.desc(), BackfillRun.id.desc())
            .limit(1)
        ).first()
        if run is None:
            return None

        finished_jobs = run.completed_job_count + run.failed_job_count
        progress = round(finished_jobs / run.job_count * 100) if run.job_count else 0
        elapsed = _age_seconds(now, run.started_at) or 0
        return {
            "id": int(run.id),
            "requested_from_date": run.requested_from_date.isoformat(),
            "requested_to_date": run.requested_to_date.isoformat(),
            "status": _enum_value(run.status),
            "vehicle_count": int(run.vehicle_count),
            "job_count": int(run.job_count),
            "completed_job_count": int(run.completed_job_count),
            "failed_job_count": int(run.failed_job_count),
            "points_received": int(run.points_received),
            "points_upserted": int(run.points_upserted),
            "started_at": _iso(run.started_at),
            "progress_percent": progress,
            "eta_seconds": estimate_eta_seconds(
                elapsed,
                completed_jobs=run.completed_job_count,
                total_jobs=run.job_count,
            ),
        }

---

# src/gps_density/eupfin/models.py L112-141
class BackfillRun(Base):
    __tablename__ = "backfill_runs"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    requested_from_date: Mapped[date] = mapped_column(Date, nullable=False)
    requested_to_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[RunStatus] = mapped_column(RUN_STATUS_TYPE, nullable=False)
    trigger_source: Mapped[BackfillTriggerSource] = mapped_column(
        BACKFILL_TRIGGER_SOURCE_TYPE,
        nullable=False,
        default=BackfillTriggerSource.MANUAL,
    )
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    requested_by: Mapped[str] = mapped_column(Text, nullable=False, default="cli")
    build_map_after: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    vehicle_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    job_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed_job_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_job_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    points_received: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    points_upserted: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)
    cancel_requested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    cancel_requested_by: Mapped[str | None] = mapped_column(Text)

---

# web/src/features/dashboard/dashboard-types.ts L44-59
export type DashboardRun = {
  id: number;
  requested_from_date: string;
  requested_to_date: string;
  status: "running";
  vehicle_count: number;
  job_count: number;
  completed_job_count: number;
  failed_job_count: number;
  points_received: number;
  points_upserted: number;
  started_at: string;
  progress_percent: number;
  eta_seconds: number | null;
};


---

# src/gps_density/cli.py L227-256
def _run_eupfin_backfill(
    from_date: date,
    to_date: date,
    *,
    resume: bool,
    limit_vehicles: int | None,
) -> int:
    try:
        settings = load_settings()
        service = _create_backfill_service(settings)
        summary = service.run(
            from_date,
            to_date,
            resume=resume,
            limit_vehicles=limit_vehicles,
        )
    except SQLAlchemyError:
        _print_error_message("Database operation failed")
        return 1
    except (SettingsError, EupfinError, BackfillAlreadyRunning) as error:
        _print_error(error)
        return 1

    print(json.dumps(asdict(summary), ensure_ascii=False, indent=2, default=str))
    return (
        0
        if summary.status is RunStatus.COMPLETED
        and summary.failed_job_count == 0
        else 1
    )

---

# src/gps_density/operations/repository.py L205-284
    def schedule_daily_reconciliation(
        self,
        now: datetime,
        *,
        lookback_days: int,
        local_time: time,
    ) -> int | None:
        if lookback_days <= 0:
            raise ValueError("lookback_days must be greater than zero")
        local_now = now.astimezone(VIETNAM_TZ)
        scheduled_at = datetime.combine(
            local_now.date(),
            local_time,
            tzinfo=VIETNAM_TZ,
        )
        if local_now < scheduled_at:
            return None

        local_day_start = datetime.combine(
            local_now.date(),
            time.min,
            tzinfo=VIETNAM_TZ,
        )
        local_day_end = local_day_start + timedelta(days=1)
        with self._session_factory.begin() as session:
            existing_run_id = session.scalar(
                select(BackfillRun.id)
                .where(
                    BackfillRun.trigger_source
                    == BackfillTriggerSource.RECONCILIATION,
                    BackfillRun.requested_by == "scheduler",
                    BackfillRun.started_at >= local_day_start,
                    BackfillRun.started_at < local_day_end,
                )
                .limit(1)
            )
            if existing_run_id is not None:
                return None

            vehicle_ids = tuple(
                session.scalars(
                    select(Vehicle.id)
                    .where(Vehicle.is_active.is_(True))
                    .order_by(Vehicle.id)
                    .with_for_update()
                ).all()
            )
            to_date = local_now.date() - timedelta(days=1)
            from_date = to_date - timedelta(days=lookback_days - 1)
            windows = build_daily_windows(from_date, to_date)
            candidates = self._enqueueable_backfill_windows(
                session,
                vehicle_ids,
                windows,
            )
            candidate_vehicle_ids = tuple(
                sorted({vehicle_id for vehicle_id, _window in candidates})
            )
            run = BackfillRun(
                requested_from_date=from_date,
                requested_to_date=to_date,
                status=RunStatus.RUNNING if candidates else RunStatus.COMPLETED,
                trigger_source=BackfillTriggerSource.RECONCILIATION,
                priority=200,
                requested_by="scheduler",
                build_map_after=False,
                vehicle_count=len(candidate_vehicle_ids),
                job_count=len(candidates),
                completed_job_count=0,
                failed_job_count=0,
                points_received=0,
                points_upserted=0,
                started_at=now,
                finished_at=None if candidates else now,
            )
            session.add(run)
            session.flush()
            if candidate_vehicle_ids:
                session.execute(
                    insert(BackfillRunVehicle).values(

---

# src/gps_density/operations/repository.py L2262-2329
    def _enqueue_reconciliation_gap(
        self,
        session: Session,
        vehicle_id: int,
        gap_start: datetime | None,
        gap_end: datetime | None,
        now: datetime,
    ) -> int | None:
        if gap_start is None or gap_end is None or gap_end <= gap_start:
            return None
        from_date = gap_start.astimezone(VIETNAM_TZ).date()
        to_date = (gap_end - timedelta(microseconds=1)).astimezone(
            VIETNAM_TZ
        ).date()
        windows = build_daily_windows(from_date, to_date)
        candidates = self._enqueueable_backfill_windows(
            session,
            (vehicle_id,),
            windows,
        )
        if not candidates:
            return None
        run = BackfillRun(
            requested_from_date=from_date,
            requested_to_date=to_date,
            status=RunStatus.RUNNING,
            trigger_source=BackfillTriggerSource.RECONCILIATION,
            priority=200,
            requested_by="live-worker",
            build_map_after=False,
            vehicle_count=1,
            job_count=len(candidates),
            completed_job_count=0,
            failed_job_count=0,
            points_received=0,
            points_upserted=0,
            started_at=now,
        )
        session.add(run)
        session.flush()
        session.add(BackfillRunVehicle(run_id=run.id, vehicle_id=vehicle_id))
        values = [
            {
                "vehicle_id": vehicle_id,
                "window_start": window.start,
                "window_end": window.end,
                "status": JobStatus.PENDING,
                "attempt_count": 0,
                "attempts_in_run": 0,
                "run_id": run.id,
                "points_received": 0,
                "points_upserted": 0,
                "created_at": now,
                "updated_at": now,
            }
            for _candidate_vehicle_id, window in candidates
        ]
        inserted_ids = session.scalars(
            insert(BackfillJob)
            .values(values)
            .on_conflict_do_nothing()
            .returning(BackfillJob.id)
        ).all()
        run.job_count = len(inserted_ids)
        if not inserted_ids:
            run.status = RunStatus.COMPLETED
            run.finished_at = now
        return run.id

---

# src/gps_density/eupfin/service.py L37-38
class BackfillAlreadyRunning(RuntimeError):
    pass

---

# src/gps_density/dashboard/queries.py L441-444
def _age_seconds(now: datetime, value: datetime | None) -> int | None:
    if value is None:
        return None
    return max(0, int((now - value).total_seconds()))

---

# src/gps_density/eupfin/repository.py L66-84
    def create_run(self, from_date: date, to_date: date) -> int:
        if from_date > to_date:
            raise ValueError("from_date must be on or before to_date")
        with self._session_factory.begin() as session:
            run = BackfillRun(
                requested_from_date=from_date,
                requested_to_date=to_date,
                status=RunStatus.RUNNING,
                vehicle_count=0,
                job_count=0,
                completed_job_count=0,
                failed_job_count=0,
                points_received=0,
                points_upserted=0,
                started_at=datetime.now(timezone.utc),
            )
            session.add(run)
            session.flush()
            return run.id

---

# src/gps_density/operations/command_repository.py L1116-1123
def _run_audit_snapshot(run: BackfillRun) -> dict[str, object]:
    return {
        "status": run.status.value,
        "failed_job_count": run.failed_job_count,
        "finished_at": _json_safe(run.finished_at),
        "cancel_requested_at": _json_safe(run.cancel_requested_at),
        "cancel_requested_by": run.cancel_requested_by,
    }

---

# src/gps_density/eupfin/models.py L52-53
class Base(DeclarativeBase):
    pass
````


## s_40d051cf3e9ef3ae — I14

**Câu hỏi:** If `RoleRepository.list_audit_events`'s pagination validation changes, which service method is directly affected?

**Ý gold (1):**

1. Its only caller, RoleService.list_audit_events, which passes the page/page_size straight through without validating them itself.

**Ngữ cảnh:**

````text
# src/gps_density/roles/repository.py L122-176
    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        if page < 1 or not 1 <= page_size <= 100:
            raise RoleValidationError("AUDIT_PAGINATION_INVALID")
        conditions = []
        if actor_user_id is not None:
            conditions.append(
                SecurityAuditEvent.actor_user_id == actor_user_id
            )
        if action:
            conditions.append(SecurityAuditEvent.action == action.strip())
        if from_at is not None:
            conditions.append(SecurityAuditEvent.created_at >= from_at)
        if to_at is not None:
            conditions.append(SecurityAuditEvent.created_at <= to_at)
        with self._session_factory() as session:
            total = session.scalar(
                select(func.count())
                .select_from(SecurityAuditEvent)
                .where(*conditions)
            )
            rows = session.scalars(
                select(SecurityAuditEvent)
                .where(*conditions)
                .order_by(
                    SecurityAuditEvent.created_at.desc(),
                    SecurityAuditEvent.id.desc(),
                )
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
            items = tuple(
                AuditEventView(
                    id=row.id,
                    actor_user_id=row.actor_user_id,
                    action=row.action,
                    target_type=row.target_type,
                    target_id=row.target_id,
                    result=row.result,
                    request_id=row.request_id,
                    ip_address=row.ip_address,
                    changes=dict(row.changes_json),
                    created_at=row.created_at,
                )
                for row in rows
            )
        return Page(items, int(total or 0), page, page_size)

---

# src/gps_density/roles/router.py L150-176
    def list_audit_events(
        principal: Annotated[
            Principal, Depends(require_permission("audit.view"))
        ],
        actor_user_id: UUID | None = None,
        action: str | None = Query(default=None, max_length=100),
        from_at: datetime | None = Query(default=None, alias="from"),
        to_at: datetime | None = Query(default=None, alias="to"),
        page: int = Query(default=1, ge=1),
        page_size: int = Query(default=20, ge=1, le=100),
    ) -> AuditEventListResponse:
        result = _run_role_operation(
            lambda: role_service.list_audit_events(
                actor_user_id=actor_user_id,
                action=action,
                from_at=from_at,
                to_at=to_at,
                page=page,
                page_size=page_size,
            )
        )
        return AuditEventListResponse(
            items=tuple(_audit_response(item) for item in result.items),
            total=result.total,
            page=result.page,
            page_size=result.page_size,
        )

---

# src/gps_density/roles/service.py L31-48
    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        return self._repository.list_audit_events(
            actor_user_id=actor_user_id,
            action=action,
            from_at=from_at,
            to_at=to_at,
            page=page,
            page_size=page_size,
        )

---

# src/gps_density/roles/schemas.py L66-70
class AuditEventListResponse(BaseModel):
    items: tuple[AuditEventResponse, ...]
    total: int
    page: int
    page_size: int

---

# src/gps_density/roles/repository.py L77-156
class RoleRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_permissions(self) -> tuple[PermissionView, ...]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(Permission).order_by(Permission.sort_order, Permission.key)
            ).all()
            return tuple(self._permission_view(row) for row in rows)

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

    def get_role(self, role_id: UUID) -> RoleDetail | None:
        with self._session_factory() as session:
            role = session.get(Role, role_id)
            if role is None:
                return None
            return self._role_detail(session, role)

    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        if page < 1 or not 1 <= page_size <= 100:
            raise RoleValidationError("AUDIT_PAGINATION_INVALID")
        conditions = []
        if actor_user_id is not None:
            conditions.append(
                SecurityAuditEvent.actor_user_id == actor_user_id
            )
        if action:
            conditions.append(SecurityAuditEvent.action == action.strip())
        if from_at is not None:
            conditions.append(SecurityAuditEvent.created_at >= from_at)
        if to_at is not None:
            conditions.append(SecurityAuditEvent.created_at <= to_at)
        with self._session_factory() as session:
            total = session.scalar(
                select(func.count())
                .select_from(SecurityAuditEvent)
                .where(*conditions)
            )
            rows = session.scalars(
                select(SecurityAuditEvent)
                .where(*conditions)
                .order_by(
                    SecurityAuditEvent.created_at.desc(),
                    SecurityAuditEvent.id.desc(),

---

# src/gps_density/roles/service.py L12-91
class RoleService:
    def __init__(
        self,
        repository: RoleRepository,
        *,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._now = now or (lambda: datetime.now(timezone.utc))

    def list_roles(self) -> tuple[RoleSummary, ...]:
        return self._repository.list_roles()

    def get_role(self, role_id: UUID) -> RoleDetail | None:
        return self._repository.get_role(role_id)

    def list_permissions(self) -> tuple[PermissionView, ...]:
        return self._repository.list_permissions()

    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        return self._repository.list_audit_events(
            actor_user_id=actor_user_id,
            action=action,
            from_at=from_at,
            to_at=to_at,
            page=page,
            page_size=page_size,
        )

    def create_role(
        self,
        *,
        actor_id: UUID,
        name: str,
        description: str,
        permission_keys: tuple[str, ...],
    ) -> RoleDetail:
        clean_name, normalized_name, clean_description = self._validated_text(
            name, description
        )
        keys = self._unique_permission_keys(permission_keys)
        return self._repository.create_role(
            actor_id=actor_id,
            name=clean_name,
            normalized_name=normalized_name,
            description=clean_description,
            permission_keys=keys,
            now=self._now(),
        )

    def update_role(
        self,
        *,
        actor_id: UUID,
        role_id: UUID,
        name: str,
        description: str,
        permission_keys: tuple[str, ...],
        expected_version: int,
    ) -> RoleDetail:
        if expected_version < 1:
            raise RoleValidationError("ROLE_VERSION_INVALID")
        clean_name, normalized_name, clean_description = self._validated_text(
            name, description
        )
        keys = self._unique_permission_keys(permission_keys)
        return self._repository.update_role(
            actor_id=actor_id,
            role_id=role_id,
            name=clean_name,
            normalized_name=normalized_name,

---

# src/gps_density/roles/router.py L202-214
def _audit_response(event: AuditEventView) -> AuditEventResponse:
    return AuditEventResponse(
        id=event.id,
        actor_user_id=event.actor_user_id,
        action=event.action,
        target_type=event.target_type,
        target_id=event.target_id,
        result=event.result,
        request_id=event.request_id,
        ip_address=event.ip_address,
        changes=event.changes,
        created_at=event.created_at,
    )

---

# src/gps_density/operations/command_repository.py L131-135
class AuditChange:
    entity_type: str
    entity_id: str | None
    before: Mapping[str, object]
    after: Mapping[str, object]

---

# src/gps_density/roles/repository.py L64-74
class AuditEventView:
    id: int
    actor_user_id: UUID | None
    action: str
    target_type: str
    target_id: str
    result: str
    request_id: str | None
    ip_address: str | None
    changes: dict[str, object]
    created_at: datetime

---

# src/gps_density/roles/repository.py L360-381
    def _add_audit(
        session: Session,
        *,
        actor_id: UUID,
        action: str,
        role_id: UUID,
        changes: dict[str, object],
        now: datetime,
    ) -> None:
        session.add(
            SecurityAuditEvent(
                actor_user_id=actor_id,
                action=action,
                target_type="role",
                target_id=str(role_id),
                result="success",
                request_id=None,
                ip_address=None,
                changes_json=sanitize_audit_changes(changes),
                created_at=now,
            )
        )

---

# web/src/features/operations/operations-types.ts L228-229
export type Pagination = { limit: number; offset: number };


---

# web/src/features/operations/operations-api.ts L189-196
function appendPagination(
  query: URLSearchParams,
  pagination: Pagination,
): void {
  query.set("limit", String(pagination.limit));
  query.set("offset", String(pagination.offset));
}


---

# web/src/features/operations/operations-api.ts L197-202
function paginationQuery(pagination: Pagination): string {
  const query = new URLSearchParams();
  appendPagination(query, pagination);
  return query.toString();
}


---

# src/gps_density/roles/schemas.py L17-19
class PermissionListResponse(BaseModel):
    items: tuple[PermissionResponse, ...]
    total: int
````


## s_03c09b305c785c35 — H03

**Câu hỏi:** How does the GPS provider client classify HTTP and API errors into retryable, fatal and job-level errors?

**Ý gold (4):**

1. Network errors, HTTP 429 and 5xx -> RetryableEupfinError (with Retry-After)
2. 401/403 -> FatalEupfinError
3. other non-2xx or malformed payload -> JobEupfinError
4. API status 4 -> fatal, status 2 -> retryable, other non-1 -> job error.

**Ngữ cảnh:**

````text
# src/gps_density/eupfin/api.py L43-44
class JobEupfinError(EupfinError):
    """A non-retryable failure limited to one ingestion job."""

---

# src/gps_density/eupfin/api.py L24-36
class RetryableEupfinError(EupfinError):
    """A transient failure that may succeed on a later attempt."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        retry_after_seconds: float | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.retry_after_seconds = retry_after_seconds

---

# src/gps_density/eupfin/api.py L140-145
    def _raise_api_status(endpoint: str, status: int) -> NoReturn:
        if status == 4:
            raise FatalEupfinError(f"Eupfin status {status} from {endpoint}")
        if status == 2:
            raise RetryableEupfinError(f"Eupfin status {status} from {endpoint}")
        raise JobEupfinError(f"Eupfin status {status} from {endpoint}")

---

# web/src/features/operations/status/map-refresh-modal.tsx L24-34
function apiErrorMessage(error: unknown): string {
  if (!(error instanceof ApiClientError)) {
    return "Không thể gửi yêu cầu. Vui lòng thử lại.";
  }
  const prefix = error.status === 409 ? "Xung đột: " : "";
  const requestId = error.status === 503 && error.requestId
    ? ` Mã yêu cầu: ${error.requestId}.`
    : "";
  return `${prefix}${error.message}${requestId}`;
}


---

# src/gps_density/eupfin/api.py L39-40
class FatalEupfinError(EupfinError):
    """A configuration or account failure that should stop the run."""

---

# src/gps_density/eupfin/api.py L20-21
class EupfinError(RuntimeError):
    """Base class for sanitized Eupfin request errors."""

---

# src/gps_density/operations/fleet_sync.py L146-162
    def _apply_rate_limit_cooldown(
        self,
        error: RetryableEupfinError,
    ) -> None:
        if error.status_code != 429:
            return
        now = self._now()
        delay = (
            60.0
            if error.retry_after_seconds is None
            else max(0.0, error.retry_after_seconds)
        )
        self._repository.apply_provider_cooldown(
            now + timedelta(seconds=delay),
            str(error),
            now,
        )

---

# src/gps_density/operations/scheduler.py L199-216
    def _apply_rate_limit_cooldown(
        self,
        error: RetryableEupfinError,
    ) -> datetime | None:
        if error.status_code != 429:
            return None
        now = self._now()
        delay = (
            60.0
            if error.retry_after_seconds is None
            else max(0.0, error.retry_after_seconds)
        )
        self._repository.apply_provider_cooldown(
            now + timedelta(seconds=delay),
            str(error),
            now,
        )
        return now

---

# src/gps_density/eupfin/api.py L105-137
    def _request_result(
        self, endpoint: str, *, params: Mapping[str, str] | None = None
    ) -> Any:
        try:
            response = self._client.get(f"{self._base_url}{endpoint}", params=params)
        except httpx.RequestError as error:
            raise RetryableEupfinError(f"Request failed for {endpoint}") from error

        if response.status_code == 429 or response.status_code >= 500:
            raise RetryableEupfinError(
                f"HTTP {response.status_code} from {endpoint}",
                status_code=response.status_code,
                retry_after_seconds=_parse_retry_after(
                    response.headers.get("Retry-After")
                ),
            )
        if response.status_code in (401, 403):
            raise FatalEupfinError(f"HTTP {response.status_code} from {endpoint}")
        if not response.is_success:
            raise JobEupfinError(f"HTTP {response.status_code} from {endpoint}")

        try:
            payload = _require_mapping(response.json())
            status = _required_int(payload, "status")
        except (KeyError, TypeError, ValueError) as error:
            raise JobEupfinError(f"Malformed payload from {endpoint}") from error

        if status == 1:
            try:
                return payload["result"]
            except KeyError as error:
                raise JobEupfinError(f"Malformed payload from {endpoint}") from error
        self._raise_api_status(endpoint, status)

---

# src/gps_density/operations/backfill_worker.py L251-267
    def _apply_rate_limit_cooldown(
        self,
        error: RetryableEupfinError,
    ) -> None:
        if error.status_code != 429:
            return
        now = self._now()
        delay = (
            60.0
            if error.retry_after_seconds is None
            else max(0.0, error.retry_after_seconds)
        )
        self._repository.apply_provider_cooldown(
            now + timedelta(seconds=delay),
            str(error),
            now,
        )

---

# src/gps_density/eupfin/api.py L47-126
class EupfinClient:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        consumer_id: str,
        *,
        timeout_seconds: float = 60,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._client = httpx.Client(
            headers={
                "X-Eupfin-Api-Key": api_key,
                "Consumer-Id": consumer_id,
            },
            timeout=timeout_seconds,
            transport=transport,
        )

    def get_cars(self) -> tuple[VehiclePayload, ...]:
        endpoint = "/cars"
        result = self._request_result(endpoint)
        try:
            cars = _require_sequence(result)
            return tuple(_parse_vehicle(car) for car in cars)
        except (KeyError, TypeError, ValueError) as error:
            raise JobEupfinError(f"Malformed payload from {endpoint}") from error

    def get_history(
        self, vehicle_no: str, start: datetime, end: datetime
    ) -> HistoryPayload:
        endpoint = "/gps/history"
        result = self._request_result(
            endpoint,
            params={
                "vehicleNo": vehicle_no,
                "startTime": start.isoformat(),
                "endTime": end.isoformat(),
            },
        )
        try:
            payload = _require_mapping(result)
            details = _require_sequence(payload["details"])
            result_vehicle_no = _required_string(payload, "vehicleNo")
            return HistoryPayload(
                vehicle_no=result_vehicle_no,
                total_mile=_optional_float(payload, "totalMile"),
                points=tuple(
                    _parse_point(point, result_vehicle_no) for point in details
                ),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise JobEupfinError(f"Malformed payload from {endpoint}") from error

    def close(self) -> None:
        self._client.close()

    def _request_result(
        self, endpoint: str, *, params: Mapping[str, str] | None = None
    ) -> Any:
        try:
            response = self._client.get(f"{self._base_url}{endpoint}", params=params)
        except httpx.RequestError as error:
            raise RetryableEupfinError(f"Request failed for {endpoint}") from error

        if response.status_code == 429 or response.status_code >= 500:
            raise RetryableEupfinError(
                f"HTTP {response.status_code} from {endpoint}",
                status_code=response.status_code,
                retry_after_seconds=_parse_retry_after(
                    response.headers.get("Retry-After")
                ),
            )
        if response.status_code in (401, 403):
            raise FatalEupfinError(f"HTTP {response.status_code} from {endpoint}")
        if not response.is_success:
            raise JobEupfinError(f"HTTP {response.status_code} from {endpoint}")

        try:

---

# src/gps_density/eupfin/worker.py L29-108
class BackfillWorker:
    def __init__(
        self,
        repository_factory: Callable[[], EupfinRepository],
        client: EupfinClient,
        *,
        lease_minutes: int,
        request_delay_seconds: float,
        now: Callable[[], datetime],
        sleep: Callable[[float], None] = system_sleep,
    ) -> None:
        if lease_minutes <= 0:
            raise ValueError("lease_minutes must be greater than zero")
        if request_delay_seconds < 0:
            raise ValueError("request_delay_seconds must be zero or greater")
        self._repository_factory = repository_factory
        self._client = client
        self._lease_minutes = lease_minutes
        self._request_delay_seconds = request_delay_seconds
        self._now = now
        self._sleep = sleep

    def run(self, run_id: int) -> WorkerResult:
        repository = self._repository_factory()
        completed_jobs = 0
        failed_jobs = 0
        points_received_total = 0
        points_upserted_total = 0

        while True:
            claimed = repository.claim_next_job(
                run_id, self._now(), self._lease_minutes
            )
            if claimed is None:
                retry_at = repository.earliest_retry_at(run_id)
                if retry_at is None:
                    break
                wait_seconds = (retry_at - self._now()).total_seconds()
                if wait_seconds > 0:
                    self._sleep(wait_seconds)
                continue

            try:
                history = self._client.get_history(
                    claimed.plate_number,
                    claimed.window_start,
                    claimed.window_end,
                )
                if history.vehicle_no != claimed.plate_number:
                    raise JobEupfinError(
                        "History vehicle does not match the claimed job"
                    )
                fetched_at = self._now()
                rows = tuple(
                    normalize_point(claimed.vehicle_id, point, fetched_at)
                    for point in history.points
                )
                points_received = len(history.points)
                points_upserted = repository.complete_job_with_points(
                    claimed.id,
                    rows,
                    points_received=points_received,
                    finished_at=self._now(),
                )
                completed_jobs += 1
                points_received_total += points_received
                points_upserted_total += points_upserted
            except FatalEupfinError:
                raise
            except RetryableEupfinError as error:
                attempt_index = claimed.attempts_in_run - 1
                if attempt_index < len(RETRY_DELAYS_SECONDS):
                    retry_delay = RETRY_DELAYS_SECONDS[attempt_index]
                    repository.schedule_retry(
                        claimed.id,
                        str(error),
                        self._now() + timedelta(seconds=retry_delay),
                    )
                else:
                    repository.fail_job(claimed.id, str(error), self._now())

---

# src/gps_density/operations/provider.py L15-16
class ProviderCircuitOpenError(RuntimeError):
    """Raised before HTTP when the shared provider circuit is open."""

---

# src/gps_density/operations/backfill_worker.py L270-281
    def _failed_result(
        job_id: int,
        error: BaseException,
    ) -> ReconciliationWorkerResult:
        return ReconciliationWorkerResult(
            claimed=True,
            completed=False,
            job_id=job_id,
            points_received=0,
            points_changed=0,
            error=str(error),
        )

---

# src/gps_density/operations/backfill_worker.py L20-26
class ReconciliationWorkerResult:
    claimed: bool
    completed: bool
    job_id: int | None
    points_received: int
    points_changed: int
    error: str | None = None
````


## s_595301d4fd677562 — I18

**Câu hỏi:** If RoleRepository._require_permissions stops validating permission keys, which two methods become exposed to role/permission mismatches being stored?

**Ý gold (1):**

1. RoleRepository.create_role and RoleRepository.update_role, both of which call it before writing RolePermission rows for the submitted keys.

**Ngữ cảnh:**

````text
# src/gps_density/roles/repository.py L323-333
    def _require_permissions(
        session: Session,
        permission_keys: tuple[str, ...],
    ) -> None:
        existing = set(
            session.scalars(
                select(Permission.key).where(Permission.key.in_(permission_keys))
            ).all()
        )
        if existing != set(permission_keys):
            raise RoleValidationError("ROLE_PERMISSION_NOT_FOUND")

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

# src/gps_density/accounts/router.py L300-306
def _require_dynamic_permission(principal: Principal, permission_key: str) -> None:
    if permission_key not in principal.permission_keys:
        raise ApiError(
            403,
            "PERMISSION_DENIED",
            "Bạn không có quyền thực hiện chức năng này.",
        )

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

# src/gps_density/roles/repository.py L336-357
    def _replace_permissions(
        session: Session,
        role_id: UUID,
        permission_keys: tuple[str, ...],
        *,
        actor_id: UUID,
        now: datetime,
    ) -> None:
        session.execute(
            delete(RolePermission).where(RolePermission.role_id == role_id)
        )
        session.add_all(
            [
                RolePermission(
                    role_id=role_id,
                    permission_key=key,
                    assigned_by_id=actor_id,
                    assigned_at=now,
                )
                for key in permission_keys
            ]
        )

---

# src/gps_density/roles/schemas.py L34-35
class RoleDetailResponse(RoleSummaryResponse):
    permission_keys: tuple[str, ...]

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

# src/gps_density/roles/repository.py L59-60
class RoleDetail(RoleSummary):
    permissions: tuple[PermissionView, ...]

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

# src/gps_density/roles/repository.py L32-33
class RoleValidationError(RoleDomainError):
    """Raised when role input references invalid data."""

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

# src/gps_density/roles/repository.py L28-29
class RoleConflict(RoleDomainError):
    """Raised when current role state rejects a mutation."""

---

# web/src/features/admin/admin-types.ts L66-69
export type RoleDetail = RoleSummary & {
  permission_keys: string[];
};


---

# src/gps_density/roles/schemas.py L43-46
class CreateRoleRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=2_000)
    permission_keys: tuple[str, ...] = Field(default=(), max_length=100)

---

# src/gps_density/roles/repository.py L77-156
class RoleRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_permissions(self) -> tuple[PermissionView, ...]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(Permission).order_by(Permission.sort_order, Permission.key)
            ).all()
            return tuple(self._permission_view(row) for row in rows)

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

    def get_role(self, role_id: UUID) -> RoleDetail | None:
        with self._session_factory() as session:
            role = session.get(Role, role_id)
            if role is None:
                return None
            return self._role_detail(session, role)

    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        if page < 1 or not 1 <= page_size <= 100:
            raise RoleValidationError("AUDIT_PAGINATION_INVALID")
        conditions = []
        if actor_user_id is not None:
            conditions.append(
                SecurityAuditEvent.actor_user_id == actor_user_id
            )
        if action:
            conditions.append(SecurityAuditEvent.action == action.strip())
        if from_at is not None:
            conditions.append(SecurityAuditEvent.created_at >= from_at)
        if to_at is not None:
            conditions.append(SecurityAuditEvent.created_at <= to_at)
        with self._session_factory() as session:
            total = session.scalar(
                select(func.count())
                .select_from(SecurityAuditEvent)
                .where(*conditions)
            )
            rows = session.scalars(
                select(SecurityAuditEvent)
                .where(*conditions)
                .order_by(
                    SecurityAuditEvent.created_at.desc(),
                    SecurityAuditEvent.id.desc(),

---

# src/gps_density/roles/service.py L12-91
class RoleService:
    def __init__(
        self,
        repository: RoleRepository,
        *,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._now = now or (lambda: datetime.now(timezone.utc))

    def list_roles(self) -> tuple[RoleSummary, ...]:
        return self._repository.list_roles()

    def get_role(self, role_id: UUID) -> RoleDetail | None:
        return self._repository.get_role(role_id)

    def list_permissions(self) -> tuple[PermissionView, ...]:
        return self._repository.list_permissions()

    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        return self._repository.list_audit_events(
            actor_user_id=actor_user_id,
            action=action,
            from_at=from_at,
            to_at=to_at,
            page=page,
            page_size=page_size,
        )

    def create_role(
        self,
        *,
        actor_id: UUID,
        name: str,
        description: str,
        permission_keys: tuple[str, ...],
    ) -> RoleDetail:
        clean_name, normalized_name, clean_description = self._validated_text(
            name, description
        )
        keys = self._unique_permission_keys(permission_keys)
        return self._repository.create_role(
            actor_id=actor_id,
            name=clean_name,
            normalized_name=normalized_name,
            description=clean_description,
            permission_keys=keys,
            now=self._now(),
        )

    def update_role(
        self,
        *,
        actor_id: UUID,
        role_id: UUID,
        name: str,
        description: str,
        permission_keys: tuple[str, ...],
        expected_version: int,
    ) -> RoleDetail:
        if expected_version < 1:
            raise RoleValidationError("ROLE_VERSION_INVALID")
        clean_name, normalized_name, clean_description = self._validated_text(
            name, description
        )
        keys = self._unique_permission_keys(permission_keys)
        return self._repository.update_role(
            actor_id=actor_id,
            role_id=role_id,
            name=clean_name,
            normalized_name=normalized_name,

---

# src/gps_density/accounts/repository.py L609-614
    def _require_roles(session: Session, role_ids: tuple[UUID, ...]) -> None:
        existing = set(
            session.scalars(select(Role.id).where(Role.id.in_(role_ids))).all()
        )
        if existing != set(role_ids):
            raise AccountValidationError("ACCOUNT_ROLE_NOT_FOUND")

---

# src/gps_density/iam/repository.py L26-31
class ReadinessPermission:
    key: str
    title_vi: str
    description_vi: str
    module: str
    sort_order: int

---

# web/src/app/protected-route.tsx L7-11
type ProtectedRouteProps = {
  children: ReactNode;
  permission?: string;
};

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


## s_d2cf21b9ff9a1555 — H14

**Câu hỏi:** What happens to nested dict or list values inside an audit log entry when it's sanitized for storage?

**Ý gold (2):**

1. sanitize_audit_value keeps None/bool/int/float as-is, truncates strings to 2000 characters, turns lists/tuples into lists of recursively sanitized items, and sends any Mapping to sanitize_audit_changes, which rebuilds the dict dropping every key matching password|token|secret|cookie|connection (case-insensitive) and sanitizing the remaining values recursively.
2. Any other object becomes {'type': <class name>}.

**Ngữ cảnh:**

````text
# src/gps_density/iam/audit.py L23-32
def sanitize_audit_value(value: object) -> object:
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return value[:2_000]
    if isinstance(value, Mapping):
        return sanitize_audit_changes(value)
    if isinstance(value, (list, tuple)):
        return [sanitize_audit_value(item) for item in value]
    return {"type": type(value).__name__}

---

# src/gps_density/iam/audit.py L13-20
def sanitize_audit_changes(
    value: Mapping[str, object],
) -> dict[str, object]:
    return {
        key: sanitize_audit_value(item)
        for key, item in value.items()
        if not SENSITIVE_AUDIT_KEYS.search(key)
    }

---

# src/gps_density/operations/repository.py L2571-2575
    def sanitize_error(self, error: str) -> str:
        sanitized = str(error)
        for secret in self._secret_values:
            sanitized = sanitized.replace(secret, "[REDACTED]")
        return sanitized[:2000]

---

# src/gps_density/operations/command_repository.py L131-135
class AuditChange:
    entity_type: str
    entity_id: str | None
    before: Mapping[str, object]
    after: Mapping[str, object]

---

# src/gps_density/operations/command_repository.py L996-1022
    def _write_audit(
        self,
        session: Session,
        *,
        actor: OperationActor,
        request_id: str,
        action: str,
        change: AuditChange,
    ) -> None:
        payload = sanitize_audit_changes(
            {
                "actor_id": str(actor.account_id),
                "request_id": request_id,
                "before": _json_safe_mapping(change.before),
                "after": _json_safe_mapping(change.after),
            }
        )
        session.add(
            OperationsAuditLog(
                action=action,
                entity_type=change.entity_type,
                entity_id=change.entity_id,
                actor=actor.email,
                payload=payload,
                created_at=self._clock(),
            )
        )

---

# src/gps_density/accounts/repository.py L714-735
    def _add_audit(
        session: Session,
        *,
        actor_id: UUID | None,
        action: str,
        user_id: UUID,
        changes: dict[str, object],
        now: datetime,
    ) -> None:
        session.add(
            SecurityAuditEvent(
                actor_user_id=actor_id,
                action=action,
                target_type="user",
                target_id=str(user_id),
                result="success",
                request_id=None,
                ip_address=None,
                changes_json=sanitize_audit_changes(changes),
                created_at=now,
            )
        )

---

# src/gps_density/roles/repository.py L360-381
    def _add_audit(
        session: Session,
        *,
        actor_id: UUID,
        action: str,
        role_id: UUID,
        changes: dict[str, object],
        now: datetime,
    ) -> None:
        session.add(
            SecurityAuditEvent(
                actor_user_id=actor_id,
                action=action,
                target_type="role",
                target_id=str(role_id),
                result="success",
                request_id=None,
                ip_address=None,
                changes_json=sanitize_audit_changes(changes),
                created_at=now,
            )
        )

---

# src/gps_density/operations/models.py L421-433
class OperationsAuditLog(Base):
    __tablename__ = "operations_audit_log"
    __table_args__ = (
        Index("ix_operations_audit_created", "created_at", "id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    entity_type: Mapped[str] = mapped_column(Text, nullable=False)
    entity_id: Mapped[str | None] = mapped_column(Text)
    actor: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

---

# src/gps_density/operations/command_repository.py L1126-1127
def _json_safe_mapping(value: Mapping[str, object]) -> dict[str, object]:
    return {key: _json_safe(item) for key, item in value.items()}

---

# src/gps_density/auth/repository.py L187-266
    def rotate_refresh(
        self,
        old_token_hash: str,
        *,
        new_access_token_hash: str,
        new_refresh_token_hash: str,
        now: datetime,
        access_ttl_seconds: int,
        refresh_idle_ttl_seconds: int,
    ) -> RotationResult:
        result = RotationResult("invalid")
        with self._session_factory.begin() as session:
            old_token = session.scalar(
                select(AuthRefreshToken)
                .where(AuthRefreshToken.token_hash == old_token_hash)
                .with_for_update()
            )
            if old_token is None:
                return result

            auth_session = session.scalar(
                select(AuthSession)
                .where(AuthSession.id == old_token.session_id)
                .with_for_update()
            )
            if auth_session is None:
                return result

            if old_token.status is not RefreshTokenStatus.ACTIVE:
                self._revoke_family(session, auth_session, now=now)
                session.add(
                    SecurityAuditEvent(
                        actor_user_id=auth_session.user_id,
                        action="auth.refresh.reuse",
                        target_type="auth_session",
                        target_id=str(auth_session.id),
                        result="blocked",
                        request_id=None,
                        ip_address=auth_session.ip_address,
                        changes_json=sanitize_audit_changes(
                            {"reason": "refresh_token_reuse"}
                        ),
                        created_at=now,
                    )
                )
                result = RotationResult("reused")
            elif (
                old_token.expires_at <= now
                or auth_session.idle_expires_at <= now
                or auth_session.absolute_expires_at <= now
            ):
                self._revoke_family(session, auth_session, now=now)
                result = RotationResult("expired")
            elif auth_session.revoked_at is not None:
                self._revoke_family(session, auth_session, now=now)
                result = RotationResult("invalid")
            else:
                user = session.get(User, auth_session.user_id)
                if user is None or user.status is not UserStatus.ACTIVE:
                    self._revoke_family(session, auth_session, now=now)
                    result = RotationResult("invalid")
                else:
                    refresh_expires_at = min(
                        now + timedelta(seconds=refresh_idle_ttl_seconds),
                        auth_session.absolute_expires_at,
                    )
                    access_expires_at = min(
                        now + timedelta(seconds=access_ttl_seconds),
                        refresh_expires_at,
                    )
                    new_refresh_token = AuthRefreshToken(
                        id=uuid4(),
                        session_id=auth_session.id,
                        token_hash=new_refresh_token_hash,
                        status=RefreshTokenStatus.ACTIVE,
                        expires_at=refresh_expires_at,
                        consumed_at=None,
                        revoked_at=None,
                        replaced_by_id=None,
                        created_at=now,

---

# src/gps_density/operations/repository.py L160-239
class OperationsRepository:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        *,
        secret_values: Sequence[str] = (),
    ) -> None:
        self._session_factory = session_factory
        self._secret_values = tuple(
            sorted({value for value in secret_values if value}, key=len, reverse=True)
        )

    def automation_config(self) -> AutomationConfig:
        with self._session_factory() as session:
            settings = session.get(AutomationSettings, 1)
            if settings is None:
                raise RuntimeError("Automation settings are not initialized")
            return AutomationConfig(
                auto_enabled=settings.auto_enabled,
                live_interval_seconds=settings.live_interval_seconds,
                live_overlap_minutes=settings.live_overlap_minutes,
                safety_lag_seconds=settings.safety_lag_seconds,
                live_catchup_threshold_minutes=(
                    settings.live_catchup_threshold_minutes
                ),
                fleet_sync_interval_seconds=settings.fleet_sync_interval_seconds,
                new_vehicle_lookback_hours=settings.new_vehicle_lookback_hours,
                vehicle_inactive_after_missed_syncs=(
                    settings.vehicle_inactive_after_missed_syncs
                ),
                reconciliation_enabled=settings.reconciliation_enabled,
                reconciliation_lookback_days=settings.reconciliation_lookback_days,
                reconciliation_local_time=settings.reconciliation_local_time,
                map_refresh_interval_seconds=settings.map_refresh_interval_seconds,
                provider_max_concurrency=settings.provider_max_concurrency,
                provider_min_request_spacing_seconds=(
                    settings.provider_min_request_spacing_seconds
                ),
                live_priority_burst=settings.live_priority_burst,
                operations_log_retention_days=(
                    settings.operations_log_retention_days
                ),
                version=settings.version,
            )

    def schedule_daily_reconciliation(
        self,
        now: datetime,
        *,
        lookback_days: int,
        local_time: time,
    ) -> int | None:
        if lookback_days <= 0:
            raise ValueError("lookback_days must be greater than zero")
        local_now = now.astimezone(VIETNAM_TZ)
        scheduled_at = datetime.combine(
            local_now.date(),
            local_time,
            tzinfo=VIETNAM_TZ,
        )
        if local_now < scheduled_at:
            return None

        local_day_start = datetime.combine(
            local_now.date(),
            time.min,
            tzinfo=VIETNAM_TZ,
        )
        local_day_end = local_day_start + timedelta(days=1)
        with self._session_factory.begin() as session:
            existing_run_id = session.scalar(
                select(BackfillRun.id)
                .where(
                    BackfillRun.trigger_source
                    == BackfillTriggerSource.RECONCILIATION,
                    BackfillRun.requested_by == "scheduler",
                    BackfillRun.started_at >= local_day_start,
                    BackfillRun.started_at < local_day_end,
                )
                .limit(1)

---

# src/gps_density/operations/command_repository.py L1116-1123
def _run_audit_snapshot(run: BackfillRun) -> dict[str, object]:
    return {
        "status": run.status.value,
        "failed_job_count": run.failed_job_count,
        "finished_at": _json_safe(run.finished_at),
        "cancel_requested_at": _json_safe(run.cancel_requested_at),
        "cancel_requested_by": run.cancel_requested_by,
    }

---

# src/gps_density/operations/command_repository.py L43-45
class OperationActor:
    account_id: UUID
    email: str

---

# src/gps_density/operations/command_repository.py L139-145
class CommandResult:
    resource_type: str
    resource_id: str
    response_status_code: int
    response_body: Mapping[str, object]
    audit_change: AuditChange | None
    replayed: bool = False
````


## s_3110774d049c54cd — L03

**Câu hỏi:** Where does the web frontend attach the X-CSRF-Token header to outgoing API requests?

**Ý gold (1):**

1. web/src/lib/api-client.ts buildRequestInit sets X-CSRF-Token only for unsafe methods (POST/PUT/PATCH/DELETE) on non-CSRF-exempt paths, using ensureCsrfToken, which returns the cached token or fetches it (deduplicating in-flight requests) from /api/v1/auth/csrf.

**Ngữ cảnh:**

````text
# web/src/lib/api-client.ts L156-172
export function ensureCsrfToken(): Promise<string> {
  if (csrfToken) {
    return Promise.resolve(csrfToken);
  }
  if (!csrfInFlight) {
    csrfInFlight = fetchCsrfToken()
      .then((token) => {
        csrfToken = token;
        return token;
      })
      .finally(() => {
        csrfInFlight = null;
      });
  }
  return csrfInFlight;
}


---

# web/src/lib/api-client.ts L32-35
type CsrfTokenPayload = {
  csrf_token?: unknown;
};


---

# web/src/lib/api-client.ts L177-213
async function fetchCsrfToken(): Promise<string> {
  let response: Response;
  try {
    response = await fetch(buildApiUrl(CSRF_PATH), {
      method: "GET",
      headers: { Accept: "application/json" },
      credentials: "include",
    });
  } catch {
    throw new ApiClientError(
      0,
      "NETWORK_ERROR",
      "Không thể kết nối tới máy chủ.",
    );
  }
  if (!response.ok) {
    throw await toApiError(response);
  }
  if (!isJsonResponse(response)) {
    throw new ApiClientError(
      response.status,
      "API_RESPONSE_INVALID",
      "Máy chủ trả dữ liệu không hợp lệ.",
    );
  }

  const payload = (await response.json()) as CsrfTokenPayload;
  if (typeof payload.csrf_token !== "string" || !payload.csrf_token) {
    throw new ApiClientError(
      response.status,
      "API_RESPONSE_INVALID",
      "Máy chủ trả dữ liệu không hợp lệ.",
    );
  }
  return payload.csrf_token;
}


---

# src/gps_density/auth/router.py L80-88
    def csrf_token(
        response: Response,
        token: str | None = Cookie(default=None, alias=CSRF_COOKIE),
    ) -> CsrfTokenResponse:
        if not token:
            token = generate_opaque_token()
            _set_csrf_cookie(response, token, settings)
        response.headers["Cache-Control"] = "no-store"
        return CsrfTokenResponse(csrf_token=token)

---

# web/src/lib/api-client.ts L173-176
export function clearCsrfToken(): void {
  csrfToken = null;
}


---

# src/gps_density/auth/schemas.py L31-32
class CsrfTokenResponse(BaseModel):
    csrf_token: str

---

# src/gps_density/auth/router.py L166-179
def _set_csrf_cookie(
    response: Response,
    token: str,
    settings: AuthSettings,
) -> None:
    response.set_cookie(
        CSRF_COOKIE,
        token,
        max_age=settings.refresh_idle_ttl_seconds,
        path="/api",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )

---

# web/src/lib/api-client.ts L109-134
async function buildRequestInit(
  path: string,
  options: RequestInit,
): Promise<RequestInit> {
  const method = (options.method ?? "GET").toUpperCase();
  const headers = new Headers(options.headers);
  headers.set("Accept", "application/json");

  if (typeof options.body === "string" && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  if (UNSAFE_METHODS.has(method)) {
    if (!CSRF_EXEMPT_PATHS.has(path)) {
      headers.set("X-CSRF-Token", await ensureCsrfToken());
    }
  }

  return {
    ...options,
    method,
    headers,
    credentials: "include",
  };
}


---

# web/src/lib/api-client.ts L144-155
async function performRefresh(): Promise<boolean> {
  try {
    const response = await send(REFRESH_PATH, { method: "POST" });
    if (response.status === 401) {
      clearCsrfToken();
    }
    return response.ok;
  } catch {
    return false;
  }
}


---

# web/src/features/auth/auth-api.ts L11-20
export async function login(email: string, password: string) {
  clearCsrfToken();
  const response = await apiRequest<AuthResponse>(`${AUTH_ROOT}/login`, {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  await ensureCsrfToken();
  return response;
}


---

# web/src/features/auth/auth-api.ts L29-40
export async function logout() {
  try {
    await apiRequest<void>(`${AUTH_ROOT}/logout`, { method: "POST" });
  } catch (error) {
    if (error instanceof ApiClientError && error.status === 401) {
      clearCsrfToken();
    }
    throw error;
  }
  clearCsrfToken();
}


---

# src/gps_density/core/security.py L58-59
def generate_opaque_token() -> str:
    return secrets.token_urlsafe(32)

---

# web/src/config/runtime-config.ts L40-49
export function buildApiUrl(
  path: string,
  apiBaseUrl = getRuntimeConfig().apiBaseUrl,
): string {
  if (path !== API_NAMESPACE && !path.startsWith(`${API_NAMESPACE}/`)) {
    throw new RuntimeConfigError("API path phải nằm trong namespace /api.");
  }
  return `${normalizeApiBaseUrl(apiBaseUrl)}${path.slice(API_NAMESPACE.length)}`;
}


---

# web/src/lib/api-client.ts L246-248
function isJsonResponse(response: Response): boolean {
  return response.headers.get("Content-Type")?.includes("application/json") ?? false;
}

---

# web/src/lib/api-client.ts L36-41
export class ApiClientError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string | null;
  readonly details: Record<string, unknown> | null;


---

# web/src/lib/api-client.ts L42-61
  constructor(
    status: number,
    code: string,
    message: string,
    requestId: string | null = null,
    details: Record<string, unknown> | null = null,
  ) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
    this.details = details;
  }
}

let refreshInFlight: Promise<boolean> | null = null;
let csrfToken: string | null = null;
let csrfInFlight: Promise<string> | null = null;


---

# web/src/lib/api-client.ts L214-245
async function toApiError(response: Response): Promise<ApiClientError> {
  if (isJsonResponse(response)) {
    try {
      const payload = (await response.json()) as ApiErrorPayload;
      const code = payload.error?.code;
      const message = payload.error?.message;
      const requestId = payload.error?.request_id;
      const details = payload.error?.details;

      if (typeof code === "string" && typeof message === "string") {
        return new ApiClientError(
          response.status,
          code,
          message,
          typeof requestId === "string" ? requestId : null,
          details !== null && typeof details === "object" && !Array.isArray(details)
            ? details as Record<string, unknown>
            : null,
        );
      }
    } catch {
      // Fall through to the safe generic error below.
    }
  }

  return new ApiClientError(
    response.status,
    "API_REQUEST_FAILED",
    "Yêu cầu không thể hoàn tất.",
  );
}


---

# src/gps_density/auth/router.py L132-163
def _set_auth_cookies(
    response: Response,
    pair: TokenPair,
    settings: AuthSettings,
    *,
    csrf_token: str | None = None,
) -> None:
    common = {
        "secure": settings.cookie_secure,
        "samesite": "lax",
    }
    response.set_cookie(
        ACCESS_COOKIE,
        pair.access_token,
        max_age=settings.access_ttl_seconds,
        path="/api",
        httponly=True,
        **common,
    )
    response.set_cookie(
        REFRESH_COOKIE,
        pair.refresh_token,
        max_age=settings.refresh_idle_ttl_seconds,
        path="/api/v1/auth",
        httponly=True,
        **common,
    )
    _set_csrf_cookie(
        response,
        csrf_token or generate_opaque_token(),
        settings,
    )

---

# src/gps_density/api/middleware.py L38-86
class CsrfOriginMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, *, allowed_origins: tuple[str, ...]) -> None:
        super().__init__(app)
        self._allowed_origins = frozenset(
            origin.rstrip("/") for origin in allowed_origins
        )

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        if request.method.upper() not in UNSAFE_METHODS:
            return await call_next(request)

        origin = request.headers.get("Origin")
        if origin is not None and origin.rstrip("/") not in self._allowed_origins:
            return self._security_error(
                request,
                "SECURITY_ORIGIN_INVALID",
                "Nguồn gửi yêu cầu không được phép.",
            )

        if request.url.path in CSRF_EXEMPT_PATHS:
            return await call_next(request)

        cookie_token = request.cookies.get("haft_csrf", "")
        header_token = request.headers.get("X-CSRF-Token", "")
        if (
            not cookie_token
            or not header_token
            or not hmac.compare_digest(cookie_token, header_token)
        ):
            return self._security_error(
                request,
                "SECURITY_CSRF_INVALID",
                "Mã bảo vệ CSRF không hợp lệ.",
            )
        return await call_next(request)

    @staticmethod
    def _security_error(
        request: Request, code: str, message: str
    ) -> JSONResponse:
        request_id = str(getattr(request.state, "request_id", uuid4()))
        return JSONResponse(
            status_code=403,
            content=error_body(code, message, request_id),
        )

---

# web/src/lib/api-client.ts L62-90
export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  let response = await send(path, options);

  const method = (options.method ?? "GET").toUpperCase();
  if (
    response.status === 401
    && REFRESHABLE_METHODS.has(method)
    && !REFRESH_EXEMPT_PATHS.has(path)
  ) {
    const refreshed = await refreshSession();
    if (refreshed) {
      response = await send(path, options);
    }
  }

  if (!response.ok) {
    throw await toApiError(response);
  }

  if (response.status === 204 || !isJsonResponse(response)) {
    return undefined as T;
  }

  return (await response.json()) as T;
}


---

# web/src/config/runtime-config.ts L50-78
function normalizeApiBaseUrl(value: unknown): string {
  if (typeof value !== "string" || value !== value.trim()) {
    throw new RuntimeConfigError("API_BASE_URL không hợp lệ.");
  }
  if (value === API_NAMESPACE || value === `${API_NAMESPACE}/`) {
    return API_NAMESPACE;
  }
  if (!/^https?:\/\//i.test(value)) {
    throw new RuntimeConfigError("API_BASE_URL phải là /api hoặc URL HTTP(S).");
  }

  let parsed: URL;
  try {
    parsed = new URL(value);
  } catch {
    throw new RuntimeConfigError("API_BASE_URL không hợp lệ.");
  }
  if (
    !["http:", "https:"].includes(parsed.protocol) ||
    parsed.username ||
    parsed.password ||
    parsed.search ||
    parsed.hash ||
    ![API_NAMESPACE, `${API_NAMESPACE}/`].includes(parsed.pathname)
  ) {
    throw new RuntimeConfigError("API_BASE_URL phải trỏ chính xác tới /api.");
  }
  return `${parsed.origin}${API_NAMESPACE}`;
}

---

# web/src/lib/api-client.ts L135-143
async function refreshSession(): Promise<boolean> {
  if (!refreshInFlight) {
    refreshInFlight = performRefresh().finally(() => {
      refreshInFlight = null;
    });
  }
  return refreshInFlight;
}


---

# web/src/lib/api-client.ts L91-108
async function send(path: string, options: RequestInit): Promise<Response> {
  try {
    return await fetch(buildApiUrl(path), await buildRequestInit(path, options));
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw error;
    }
    if (error instanceof ApiClientError) {
      throw error;
    }
    throw new ApiClientError(
      0,
      "NETWORK_ERROR",
      "Không thể kết nối tới máy chủ.",
    );
  }
}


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

# web/src/config/runtime-config.ts L20-20
export class RuntimeConfigError extends Error {
````


## s_0bfaf694a98f0534 — T07

**Câu hỏi:** Trace how a request to activate an account with an emailed token is processed, including its rate limit.

**Ý gold (4):**

1. create_auth_router.activate_account
2. → LoginRateLimiter.consume('activation', ip, limit 10 per 900 s)
3. → AccountService.activate (hashes the token)
4. → AccountRepository.activate_by_token.

**Ngữ cảnh:**

````text
# src/gps_density/accounts/schemas.py L62-63
class ActivateAccountRequest(BaseModel):
    token: str = Field(min_length=1, max_length=512)

---

# src/gps_density/auth/router.py L105-127
        def activate_account(
            payload: ActivateAccountRequest,
            request: Request,
        ) -> Response:
            limiter = request.app.state.login_rate_limiter
            client_ip = request.client.host if request.client else None
            if not limiter.consume(
                "activation",
                client_ip,
                now=datetime.now(timezone.utc),
                limit=10,
                window_seconds=900,
            ):
                raise ApiError(
                    429,
                    "AUTH_RATE_LIMITED",
                    "Có quá nhiều yêu cầu. Vui lòng thử lại sau.",
                )
            try:
                account_service.activate(raw_token=payload.token)
            except AccountFailure as error:
                raise ApiError(400, error.code, error.message) from None
            return Response(status_code=204)

---

# src/gps_density/accounts/service.py L124-133
    def activate(self, *, raw_token: str) -> None:
        if not raw_token:
            raise AccountFailure(
                "ACCOUNT_ACTIVATION_INVALID",
                "Liên kết kích hoạt không hợp lệ hoặc đã hết hạn.",
            )
        self._repository.activate_by_token(
            token_hash=hash_token(raw_token, self._token_pepper),
            now=self._now(),
        )

---

# src/gps_density/accounts/repository.py L306-348
    def activate_by_token(self, *, token_hash: str, now: datetime) -> None:
        with self._session_factory.begin() as session:
            token = session.scalar(
                select(AccountActivationToken)
                .where(AccountActivationToken.token_hash == token_hash)
                .with_for_update()
            )
            if (
                token is None
                or token.used_at is not None
                or token.revoked_at is not None
                or token.expires_at <= now
            ):
                raise AccountFailure(
                    "ACCOUNT_ACTIVATION_INVALID",
                    ACTIVATION_INVALID_MESSAGE,
                )
            user = session.scalar(
                select(User).where(User.id == token.user_id).with_for_update()
            )
            if user is None or user.status is not UserStatus.PENDING_ACTIVATION:
                raise AccountFailure(
                    "ACCOUNT_ACTIVATION_INVALID",
                    ACTIVATION_INVALID_MESSAGE,
                )

            token.used_at = now
            user.status = UserStatus.ACTIVE
            user.activated_at = now
            user.disabled_at = None
            user.updated_at = now
            self._revoke_other_activation_tokens(
                session, user.id, token.id, now=now
            )
            self._cancel_pending_activation_mail(session, user.id, now=now)
            self._add_audit(
                session,
                actor_id=None,
                action="account.activate.email",
                user_id=user.id,
                changes={"method": "email"},
                now=now,
            )

---

# web/src/features/admin/admin-api.ts L89-94
export function sendAccountActivation(accountId: string): Promise<void> {
  return apiRequest(`/api/v1/accounts/${accountId}/activation-email`, {
    method: "POST",
  });
}


---

# src/gps_density/accounts/service.py L135-148
    def resend_activation(self, *, actor_id: UUID, user_id: UUID) -> None:
        now = self._now()
        raw_token = generate_opaque_token()
        self._repository.resend_activation(
            actor_id=actor_id,
            user_id=user_id,
            token_hash=hash_token(raw_token, self._token_pepper),
            token_expires_at=now
            + timedelta(hours=self._activation_ttl_hours),
            encrypted_payload=self._codec.encrypt(
                {"activation_token": raw_token}
            ),
            now=now,
        )

---

# src/gps_density/accounts/repository.py L688-711
    def _cancel_pending_activation_mail(
        session: Session,
        user_id: UUID,
        *,
        now: datetime,
    ) -> None:
        session.execute(
            update(EmailOutbox)
            .where(
                EmailOutbox.user_id == user_id,
                EmailOutbox.template == "account_activation",
                EmailOutbox.status.in_(
                    (EmailOutboxStatus.PENDING, EmailOutboxStatus.RETRY)
                ),
            )
            .values(
                status=EmailOutboxStatus.FAILED,
                encrypted_payload=None,
                next_attempt_at=None,
                last_error_code="ACTIVATION_SUPERSEDED",
                last_error_message="Email kích hoạt đã được thay thế.",
                updated_at=now,
            )
        )

---

# src/gps_density/accounts/repository.py L350-403
    def resend_activation(
        self,
        *,
        actor_id: UUID,
        user_id: UUID,
        token_hash: str,
        token_expires_at: datetime,
        encrypted_payload: bytes,
        now: datetime,
    ) -> None:
        with self._session_factory.begin() as session:
            user = self._require_user(session, user_id)
            self._require_system_admin_for_target(session, actor_id, user.id)
            if user.status is not UserStatus.PENDING_ACTIVATION:
                raise AccountConflict("ACCOUNT_ACTIVATION_NOT_PENDING")
            session.execute(
                update(AccountActivationToken)
                .where(
                    AccountActivationToken.user_id == user.id,
                    AccountActivationToken.used_at.is_(None),
                    AccountActivationToken.revoked_at.is_(None),
                )
                .values(revoked_at=now)
            )
            self._cancel_pending_activation_mail(session, user.id, now=now)
            session.add(
                AccountActivationToken(
                    user_id=user.id,
                    token_hash=token_hash,
                    expires_at=token_expires_at,
                    created_at=now,
                )
            )
            session.add(
                EmailOutbox(
                    user_id=user.id,
                    recipient=user.email,
                    template="account_activation",
                    encrypted_payload=encrypted_payload,
                    status=EmailOutboxStatus.PENDING,
                    attempt_count=0,
                    next_attempt_at=now,
                    created_at=now,
                    updated_at=now,
                )
            )
            self._add_audit(
                session,
                actor_id=actor_id,
                action="account.activation.resend",
                user_id=user.id,
                changes={"email": user.normalized_email},
                now=now,
            )

---

# web/src/features/auth/auth-api.ts L41-46
export function activate(token: string) {
  return apiRequest<void>(`${AUTH_ROOT}/activate`, {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

---

# src/gps_density/mail/service.py L184-213
    def _build_message(self, claim: EmailOutboxRecord) -> OutgoingMail:
        if claim.template != "account_activation":
            raise OutboxMessageError("OUTBOX_TEMPLATE_UNSUPPORTED")
        if claim.encrypted_payload is None:
            raise OutboxMessageError("OUTBOX_PAYLOAD_INVALID")
        try:
            payload = self._codec.decrypt(claim.encrypted_payload)
        except (InvalidToken, TypeError, ValueError, UnicodeError):
            raise OutboxMessageError("OUTBOX_PAYLOAD_INVALID") from None
        token = payload.get("activation_token")
        if not isinstance(token, str) or not token:
            raise OutboxMessageError("OUTBOX_PAYLOAD_INVALID")
        activation_url = (
            f"{self._public_origin}/activate#token={quote(token, safe='')}"
        )
        safe_url = escape(activation_url, quote=True)
        return OutgoingMail(
            recipient=claim.recipient,
            subject="Kích hoạt tài khoản HAFT",
            html_body=(
                "<p>Tài khoản HAFT của bạn đã được tạo.</p>"
                f'<p><a href="{safe_url}">Kích hoạt tài khoản</a></p>'
                "<p>Liên kết này chỉ sử dụng được một lần.</p>"
            ),
            text_body=(
                "Tài khoản HAFT của bạn đã được tạo.\n"
                f"Kích hoạt tài khoản: {activation_url}\n"
                "Liên kết này chỉ sử dụng được một lần."
            ),
        )

---

# src/gps_density/accounts/router.py L183-196
    def resend_activation(
        user_id: UUID,
        principal: Annotated[
            Principal,
            Depends(require_permission("accounts.activation.send")),
        ],
    ) -> Response:
        _run_account_operation(
            lambda: account_service.resend_activation(
                actor_id=principal.user_id,
                user_id=user_id,
            )
        )
        return Response(status_code=202)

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

# web/src/features/admin/admin-api.ts L83-88
export function activateAccount(accountId: string): Promise<void> {
  return apiRequest(`/api/v1/accounts/${accountId}/activate`, {
    method: "POST",
  });
}


---

# src/gps_density/operations/command_repository.py L43-45
class OperationActor:
    account_id: UUID
    email: str

---

# src/gps_density/accounts/service.py L37-50
    def __init__(
        self,
        repository: AccountRepository,
        *,
        token_pepper: str,
        activation_ttl_hours: int,
        codec: OutboxPayloadCodec,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._token_pepper = token_pepper
        self._activation_ttl_hours = activation_ttl_hours
        self._codec = codec
        self._now = now or (lambda: datetime.now(timezone.utc))

---

# src/gps_density/accounts/repository.py L669-685
    def _revoke_other_activation_tokens(
        session: Session,
        user_id: UUID,
        used_token_id: UUID,
        *,
        now: datetime,
    ) -> None:
        session.execute(
            update(AccountActivationToken)
            .where(
                AccountActivationToken.user_id == user_id,
                AccountActivationToken.id != used_token_id,
                AccountActivationToken.used_at.is_(None),
                AccountActivationToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )

---

# src/gps_density/mail/config.py L16-20
class AccountMailSettings:
    encryption_key: str = field(repr=False)
    activation_ttl_hours: int = 48
    outbox_lease_seconds: int = 120
    outbox_max_attempts: int = 8

---

# src/gps_density/accounts/repository.py L86-87
class AccountForbidden(AccountDomainError):
    """Raised when a non-system actor targets a protected account or role."""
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


## s_1c98e551b8c7ed39 — L08

**Câu hỏi:** In the Eupfin backfill module (not the background operations runtime), which repository method puts every running backfill job whose worker lease has expired back into retry, with no attempt limit?

**Ý gold (2):**

1. eupfin/repository.py EupfinRepository.recover_expired_jobs: a bulk UPDATE sets RUNNING jobs with lease_expires_at <= now to RETRY with next_retry_at=now, lease cleared and last_error 'Worker lease expired'
2. returns the row count.

**Ngữ cảnh:**

````text
# src/gps_density/eupfin/repository.py L316-333
    def recover_expired_jobs(self, now: datetime) -> int:
        with self._session_factory.begin() as session:
            result = session.execute(
                update(BackfillJob)
                .where(
                    BackfillJob.status == JobStatus.RUNNING,
                    BackfillJob.lease_expires_at.is_not(None),
                    BackfillJob.lease_expires_at <= now,
                )
                .values(
                    status=JobStatus.RETRY,
                    next_retry_at=now,
                    lease_expires_at=None,
                    last_error="Worker lease expired",
                    updated_at=now,
                )
            )
            return int(result.rowcount or 0)

---

# src/gps_density/eupfin/worker.py L29-108
class BackfillWorker:
    def __init__(
        self,
        repository_factory: Callable[[], EupfinRepository],
        client: EupfinClient,
        *,
        lease_minutes: int,
        request_delay_seconds: float,
        now: Callable[[], datetime],
        sleep: Callable[[float], None] = system_sleep,
    ) -> None:
        if lease_minutes <= 0:
            raise ValueError("lease_minutes must be greater than zero")
        if request_delay_seconds < 0:
            raise ValueError("request_delay_seconds must be zero or greater")
        self._repository_factory = repository_factory
        self._client = client
        self._lease_minutes = lease_minutes
        self._request_delay_seconds = request_delay_seconds
        self._now = now
        self._sleep = sleep

    def run(self, run_id: int) -> WorkerResult:
        repository = self._repository_factory()
        completed_jobs = 0
        failed_jobs = 0
        points_received_total = 0
        points_upserted_total = 0

        while True:
            claimed = repository.claim_next_job(
                run_id, self._now(), self._lease_minutes
            )
            if claimed is None:
                retry_at = repository.earliest_retry_at(run_id)
                if retry_at is None:
                    break
                wait_seconds = (retry_at - self._now()).total_seconds()
                if wait_seconds > 0:
                    self._sleep(wait_seconds)
                continue

            try:
                history = self._client.get_history(
                    claimed.plate_number,
                    claimed.window_start,
                    claimed.window_end,
                )
                if history.vehicle_no != claimed.plate_number:
                    raise JobEupfinError(
                        "History vehicle does not match the claimed job"
                    )
                fetched_at = self._now()
                rows = tuple(
                    normalize_point(claimed.vehicle_id, point, fetched_at)
                    for point in history.points
                )
                points_received = len(history.points)
                points_upserted = repository.complete_job_with_points(
                    claimed.id,
                    rows,
                    points_received=points_received,
                    finished_at=self._now(),
                )
                completed_jobs += 1
                points_received_total += points_received
                points_upserted_total += points_upserted
            except FatalEupfinError:
                raise
            except RetryableEupfinError as error:
                attempt_index = claimed.attempts_in_run - 1
                if attempt_index < len(RETRY_DELAYS_SECONDS):
                    retry_delay = RETRY_DELAYS_SECONDS[attempt_index]
                    repository.schedule_retry(
                        claimed.id,
                        str(error),
                        self._now() + timedelta(seconds=retry_delay),
                    )
                else:
                    repository.fail_job(claimed.id, str(error), self._now())

---

# src/gps_density/operations/backfill_worker.py L93-125
    def __init__(
        self,
        repository: OperationsRepository,
        client: EupfinClient,
        provider_gate: ProviderGate,
        *,
        instance_id: str,
        lease_seconds: int,
        max_attempts: int,
        now: Callable[[], datetime],
        backoff_seconds: Callable[[int], float],
        lease_refresh_seconds: float | None = None,
    ) -> None:
        if lease_seconds <= 0:
            raise ValueError("lease_seconds must be greater than zero")
        if max_attempts <= 0:
            raise ValueError("max_attempts must be greater than zero")
        self._repository = repository
        self._client = client
        self._provider_gate = provider_gate
        self._instance_id = instance_id
        self._lease_seconds = lease_seconds
        self._max_attempts = max_attempts
        self._now = now
        self._backoff_seconds = backoff_seconds
        self._lease_refresh_seconds = (
            max(1.0, lease_seconds / 3)
            if lease_refresh_seconds is None
            else lease_refresh_seconds
        )
        if self._lease_refresh_seconds <= 0:
            raise ValueError("lease_refresh_seconds must be greater than zero")
        self._next_background_source = BackfillTriggerSource.RECONCILIATION

---

# src/gps_density/eupfin/repository.py L335-374
    def requeue_failed_jobs(
        self,
        run_id: int,
        vehicle_ids: Sequence[int],
        windows: Sequence[DailyWindow],
    ) -> int:
        unique_vehicle_ids = tuple(dict.fromkeys(vehicle_ids))
        unique_windows = tuple(dict.fromkeys(windows))
        if not unique_vehicle_ids or not unique_windows:
            return 0
        window_filter = or_(
            *(
                and_(
                    BackfillJob.window_start == window.start,
                    BackfillJob.window_end == window.end,
                )
                for window in unique_windows
            )
        )
        with self._session_factory.begin() as session:
            if session.get(BackfillRun, run_id) is None:
                raise ValueError(f"Unknown backfill run: {run_id}")
            result = session.execute(
                update(BackfillJob)
                .where(
                    BackfillJob.run_id == run_id,
                    BackfillJob.status == JobStatus.FAILED,
                    BackfillJob.vehicle_id.in_(unique_vehicle_ids),
                    window_filter,
                )
                .values(
                    status=JobStatus.RETRY,
                    attempts_in_run=0,
                    next_retry_at=None,
                    lease_expires_at=None,
                    finished_at=None,
                    updated_at=datetime.now(timezone.utc),
                )
            )
            return int(result.rowcount or 0)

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

# src/gps_density/cli.py L742-774
def _create_backfill_service(settings: EupfinSettings) -> BackfillService:
    engine = create_database_engine(settings.database_url)
    session_factory = create_session_factory(engine)
    secret_values = (
        settings.api_key,
        settings.consumer_id,
        settings.database_url,
    )

    def repository_factory() -> EupfinRepository:
        return EupfinRepository(session_factory, secret_values=secret_values)

    repository = repository_factory()
    client = EupfinClient(
        settings.base_url,
        settings.api_key,
        settings.consumer_id,
        timeout_seconds=settings.request_timeout_seconds,
    )
    worker = BackfillWorker(
        repository_factory,
        client,
        lease_minutes=settings.job_lease_minutes,
        request_delay_seconds=settings.request_delay_seconds,
        now=_utc_now,
    )
    return BackfillService(
        engine,
        repository,
        client,
        worker,
        now=_utc_now,
    )

---

# src/gps_density/eupfin/api.py L43-44
class JobEupfinError(EupfinError):
    """A non-retryable failure limited to one ingestion job."""

---

# src/gps_density/eupfin/service.py L42-55
    def __init__(
        self,
        engine: Engine,
        repository: EupfinRepository,
        client: EupfinClient,
        worker: BackfillWorker,
        *,
        now: Callable[[], datetime],
    ) -> None:
        self._engine = engine
        self._repository = repository
        self._client = client
        self._worker = worker
        self._now = now
````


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


## s_671a4139221bd0eb — H04

**Câu hỏi:** How is the estimated remaining time of a running backfill computed for the dashboard?

**Ý gold (4):**

1. DashboardQueries._active_run takes the most recently started BackfillRun with status RUNNING, computes elapsed = whole seconds since run.started_at (clamped to >= 0), and calls estimate_eta_seconds(elapsed, completed_jobs=run.completed_job_count, total_jobs=run.job_count).
2. estimate_eta_seconds sets remaining = max(total - completed, 0) and returns None if elapsed < 0, completed <= 0, or remaining == 0
3. otherwise round(elapsed / completed * remaining).
4. Failed jobs count toward progress_percent but not toward the ETA's completed count.

**Ngữ cảnh:**

````text
# src/gps_density/dashboard/policy.py L32-41
def estimate_eta_seconds(
    elapsed_seconds: int,
    *,
    completed_jobs: int,
    total_jobs: int,
) -> int | None:
    remaining_jobs = max(total_jobs - completed_jobs, 0)
    if elapsed_seconds < 0 or completed_jobs <= 0 or remaining_jobs == 0:
        return None
    return round(elapsed_seconds / completed_jobs * remaining_jobs)

---

# src/gps_density/dashboard/queries.py L191-222
    def _active_run(session: Session, now: datetime) -> dict[str, object] | None:
        run = session.scalars(
            select(BackfillRun)
            .where(BackfillRun.status == RunStatus.RUNNING)
            .order_by(BackfillRun.started_at.desc(), BackfillRun.id.desc())
            .limit(1)
        ).first()
        if run is None:
            return None

        finished_jobs = run.completed_job_count + run.failed_job_count
        progress = round(finished_jobs / run.job_count * 100) if run.job_count else 0
        elapsed = _age_seconds(now, run.started_at) or 0
        return {
            "id": int(run.id),
            "requested_from_date": run.requested_from_date.isoformat(),
            "requested_to_date": run.requested_to_date.isoformat(),
            "status": _enum_value(run.status),
            "vehicle_count": int(run.vehicle_count),
            "job_count": int(run.job_count),
            "completed_job_count": int(run.completed_job_count),
            "failed_job_count": int(run.failed_job_count),
            "points_received": int(run.points_received),
            "points_upserted": int(run.points_upserted),
            "started_at": _iso(run.started_at),
            "progress_percent": progress,
            "eta_seconds": estimate_eta_seconds(
                elapsed,
                completed_jobs=run.completed_job_count,
                total_jobs=run.job_count,
            ),
        }

---

# src/gps_density/eupfin/models.py L112-141
class BackfillRun(Base):
    __tablename__ = "backfill_runs"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    requested_from_date: Mapped[date] = mapped_column(Date, nullable=False)
    requested_to_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[RunStatus] = mapped_column(RUN_STATUS_TYPE, nullable=False)
    trigger_source: Mapped[BackfillTriggerSource] = mapped_column(
        BACKFILL_TRIGGER_SOURCE_TYPE,
        nullable=False,
        default=BackfillTriggerSource.MANUAL,
    )
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    requested_by: Mapped[str] = mapped_column(Text, nullable=False, default="cli")
    build_map_after: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    vehicle_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    job_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    completed_job_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    failed_job_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    points_received: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    points_upserted: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)
    cancel_requested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    cancel_requested_by: Mapped[str | None] = mapped_column(Text)

---

# web/src/features/dashboard/dashboard-types.ts L44-59
export type DashboardRun = {
  id: number;
  requested_from_date: string;
  requested_to_date: string;
  status: "running";
  vehicle_count: number;
  job_count: number;
  completed_job_count: number;
  failed_job_count: number;
  points_received: number;
  points_upserted: number;
  started_at: string;
  progress_percent: number;
  eta_seconds: number | null;
};


---

# src/gps_density/cli.py L227-256
def _run_eupfin_backfill(
    from_date: date,
    to_date: date,
    *,
    resume: bool,
    limit_vehicles: int | None,
) -> int:
    try:
        settings = load_settings()
        service = _create_backfill_service(settings)
        summary = service.run(
            from_date,
            to_date,
            resume=resume,
            limit_vehicles=limit_vehicles,
        )
    except SQLAlchemyError:
        _print_error_message("Database operation failed")
        return 1
    except (SettingsError, EupfinError, BackfillAlreadyRunning) as error:
        _print_error(error)
        return 1

    print(json.dumps(asdict(summary), ensure_ascii=False, indent=2, default=str))
    return (
        0
        if summary.status is RunStatus.COMPLETED
        and summary.failed_job_count == 0
        else 1
    )

---

# src/gps_density/eupfin/service.py L26-34
class BackfillSummary:
    run_id: int
    vehicle_count: int
    job_count: int
    completed_job_count: int
    failed_job_count: int
    points_received: int
    points_upserted: int
    status: RunStatus

---

# src/gps_density/operations/repository.py L205-284
    def schedule_daily_reconciliation(
        self,
        now: datetime,
        *,
        lookback_days: int,
        local_time: time,
    ) -> int | None:
        if lookback_days <= 0:
            raise ValueError("lookback_days must be greater than zero")
        local_now = now.astimezone(VIETNAM_TZ)
        scheduled_at = datetime.combine(
            local_now.date(),
            local_time,
            tzinfo=VIETNAM_TZ,
        )
        if local_now < scheduled_at:
            return None

        local_day_start = datetime.combine(
            local_now.date(),
            time.min,
            tzinfo=VIETNAM_TZ,
        )
        local_day_end = local_day_start + timedelta(days=1)
        with self._session_factory.begin() as session:
            existing_run_id = session.scalar(
                select(BackfillRun.id)
                .where(
                    BackfillRun.trigger_source
                    == BackfillTriggerSource.RECONCILIATION,
                    BackfillRun.requested_by == "scheduler",
                    BackfillRun.started_at >= local_day_start,
                    BackfillRun.started_at < local_day_end,
                )
                .limit(1)
            )
            if existing_run_id is not None:
                return None

            vehicle_ids = tuple(
                session.scalars(
                    select(Vehicle.id)
                    .where(Vehicle.is_active.is_(True))
                    .order_by(Vehicle.id)
                    .with_for_update()
                ).all()
            )
            to_date = local_now.date() - timedelta(days=1)
            from_date = to_date - timedelta(days=lookback_days - 1)
            windows = build_daily_windows(from_date, to_date)
            candidates = self._enqueueable_backfill_windows(
                session,
                vehicle_ids,
                windows,
            )
            candidate_vehicle_ids = tuple(
                sorted({vehicle_id for vehicle_id, _window in candidates})
            )
            run = BackfillRun(
                requested_from_date=from_date,
                requested_to_date=to_date,
                status=RunStatus.RUNNING if candidates else RunStatus.COMPLETED,
                trigger_source=BackfillTriggerSource.RECONCILIATION,
                priority=200,
                requested_by="scheduler",
                build_map_after=False,
                vehicle_count=len(candidate_vehicle_ids),
                job_count=len(candidates),
                completed_job_count=0,
                failed_job_count=0,
                points_received=0,
                points_upserted=0,
                started_at=now,
                finished_at=None if candidates else now,
            )
            session.add(run)
            session.flush()
            if candidate_vehicle_ids:
                session.execute(
                    insert(BackfillRunVehicle).values(

---

# web/src/features/dashboard/dashboard-formatters.ts L35-38
export function formatPercentile(seconds: number | null): string {
  return seconds === null ? "-" : formatDuration(seconds);
}


---

# src/gps_density/operations/repository.py L2262-2329
    def _enqueue_reconciliation_gap(
        self,
        session: Session,
        vehicle_id: int,
        gap_start: datetime | None,
        gap_end: datetime | None,
        now: datetime,
    ) -> int | None:
        if gap_start is None or gap_end is None or gap_end <= gap_start:
            return None
        from_date = gap_start.astimezone(VIETNAM_TZ).date()
        to_date = (gap_end - timedelta(microseconds=1)).astimezone(
            VIETNAM_TZ
        ).date()
        windows = build_daily_windows(from_date, to_date)
        candidates = self._enqueueable_backfill_windows(
            session,
            (vehicle_id,),
            windows,
        )
        if not candidates:
            return None
        run = BackfillRun(
            requested_from_date=from_date,
            requested_to_date=to_date,
            status=RunStatus.RUNNING,
            trigger_source=BackfillTriggerSource.RECONCILIATION,
            priority=200,
            requested_by="live-worker",
            build_map_after=False,
            vehicle_count=1,
            job_count=len(candidates),
            completed_job_count=0,
            failed_job_count=0,
            points_received=0,
            points_upserted=0,
            started_at=now,
        )
        session.add(run)
        session.flush()
        session.add(BackfillRunVehicle(run_id=run.id, vehicle_id=vehicle_id))
        values = [
            {
                "vehicle_id": vehicle_id,
                "window_start": window.start,
                "window_end": window.end,
                "status": JobStatus.PENDING,
                "attempt_count": 0,
                "attempts_in_run": 0,
                "run_id": run.id,
                "points_received": 0,
                "points_upserted": 0,
                "created_at": now,
                "updated_at": now,
            }
            for _candidate_vehicle_id, window in candidates
        ]
        inserted_ids = session.scalars(
            insert(BackfillJob)
            .values(values)
            .on_conflict_do_nothing()
            .returning(BackfillJob.id)
        ).all()
        run.job_count = len(inserted_ids)
        if not inserted_ids:
            run.status = RunStatus.COMPLETED
            run.finished_at = now
        return run.id

---

# src/gps_density/operations/repository.py L1345-1366
    def reconcile_background_runs(self, now: datetime) -> int:
        with self._session_factory.begin() as session:
            run_ids = session.scalars(
                select(BackfillRun.id)
                .where(
                    BackfillRun.status.in_(
                        (RunStatus.RUNNING, RunStatus.CANCELLING)
                    ),
                    BackfillRun.trigger_source.in_(BACKGROUND_TRIGGER_SOURCES),
                )
                .order_by(BackfillRun.id)
                .with_for_update(skip_locked=True)
            ).all()
            return sum(
                self._finalize_reconciliation_run_if_terminal(
                    session,
                    run_id,
                    now,
                    refresh_progress=True,
                )
                for run_id in run_ids
            )

---

# src/gps_density/eupfin/service.py L37-38
class BackfillAlreadyRunning(RuntimeError):
    pass

---

# src/gps_density/map_api/builder.py L39-39
    def recover_expired(self, now: datetime) -> int: ...
````


## s_ce7dd2ea21f2beec — T08

**Câu hỏi:** Trace how the dashboard endpoint builds its list of vehicles that need attention.

**Ý gold (4):**

1. create_dashboard_router.dashboard
2. → DashboardQueries.snapshot
3. → DashboardQueries._attention_vehicles
4. → attention_reason per vehicle, sorted by ATTENTION_PRIORITY.

**Ngữ cảnh:**

````text
# web/src/features/dashboard/dashboard-tables.tsx L27-97
export function DashboardTables({ snapshot }: { snapshot: DashboardSnapshot }) {
  return (
    <div className="dashboard-columns dashboard-tables">
      <section className="dashboard-section" aria-labelledby="attention-title">
        <h2 id="attention-title">Xe cần chú ý</h2>
        <div className="dashboard-table-scroll">
          <table className="data-table dashboard-table" aria-label="Xe cần chú ý">
            <thead>
              <tr>
                <th scope="col">Biển số</th>
                <th scope="col">Lý do</th>
                <th scope="col">Trạng thái</th>
                <th scope="col">Tuổi đồng bộ</th>
                <th scope="col">Tuổi GPS</th>
              </tr>
            </thead>
            <tbody>
              {snapshot.attention_vehicles.length > 0 ? (
                snapshot.attention_vehicles.map((vehicle) => (
                  <tr key={vehicle.vehicle_id}>
                    <td data-label="Biển số"><strong>{vehicle.plate_number}</strong></td>
                    <td data-label="Lý do">
                      <span className="dashboard-badge" data-tone={vehicle.reason}>
                        {REASON_LABELS[vehicle.reason]}
                      </span>
                    </td>
                    <td data-label="Trạng thái">{vehicle.sync_status}</td>
                    <td data-label="Tuổi đồng bộ">{formatDuration(vehicle.sync_age_seconds)}</td>
                    <td data-label="Tuổi GPS">{formatDuration(vehicle.gps_age_seconds)}</td>
                  </tr>
                ))
              ) : (
                <tr><td colSpan={5}>Không có xe cần chú ý</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </section>

      <section className="dashboard-section" aria-labelledby="errors-title">
        <h2 id="errors-title">Lỗi gần đây</h2>
        <div className="dashboard-table-scroll">
          <table className="data-table dashboard-table" aria-label="Lỗi gần đây">
            <thead>
              <tr>
                <th scope="col">Nguồn</th>
                <th scope="col">Đối tượng</th>
                <th scope="col">Thời gian</th>
                <th scope="col">Thông báo</th>
              </tr>
            </thead>
            <tbody>
              {snapshot.recent_errors.length > 0 ? (
                snapshot.recent_errors.map((error, index) => (
                  <tr key={`${error.source}-${error.entity_id ?? "none"}-${error.occurred_at}-${index}`}>
                    <td data-label="Nguồn">{ERROR_SOURCE_LABELS[error.source]}</td>
                    <td data-label="Đối tượng">{error.entity_id ?? "-"}</td>
                    <td data-label="Thời gian">{formatDateTime(error.occurred_at)}</td>
                    <td data-label="Thông báo" className="dashboard-error-message">{error.message}</td>
                  </tr>
                ))
              ) : (
                <tr><td colSpan={4}>Không có lỗi gần đây</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

---

# web/src/features/dashboard/dashboard-types.ts L72-79
export type AttentionVehicle = {
  vehicle_id: number;
  plate_number: string;
  reason: AttentionReason;
  sync_status: "idle" | "due" | "running" | "retry" | "paused";
  sync_age_seconds: number | null;
  gps_age_seconds: number | null;
};

---

# src/gps_density/dashboard/queries.py L325-351
    def _attention_vehicles(
        vehicles: list[dict[str, Any]],
        *,
        stale_after_seconds: int,
        limit: int,
    ) -> list[dict[str, object]]:
        items: list[dict[str, object]] = []
        for vehicle in vehicles:
            reason = attention_reason(
                vehicle["sync_status"],
                vehicle["sync_age_seconds"],
                vehicle["gps_age_seconds"],
                stale_after_seconds=stale_after_seconds,
            )
            if reason is None:
                continue
            items.append({**vehicle, "reason": reason})

        items.sort(
            key=lambda item: (
                ATTENTION_PRIORITY[item["reason"]],  # type: ignore[index]
                0 if item["gps_age_seconds"] is None else 1,
                -(item["gps_age_seconds"] or 0),  # type: ignore[operator]
                item["plate_number"],
            )
        )
        return items[:limit]

---

# src/gps_density/operations/router.py L117-128
    def vehicles(
        search: str | None = Query(None, max_length=100),
        active: bool | None = Query(None),
        limit: int = Query(50, ge=1, le=200),
        offset: int = Query(0, ge=0),
    ) -> object:
        return queries.list_vehicles(
            search=search,
            active=active,
            limit=limit,
            offset=offset,
        )

---

# web/src/features/dashboard/dashboard-types.ts L2-3
export type AttentionReason = "retry" | "without_gps" | "stale" | "due";


---

# src/gps_density/dashboard/queries.py L33-112
class DashboardQueries:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        *,
        statement_timeout_ms: int,
        offline_after_seconds: int = 45,
    ) -> None:
        self._session_factory = session_factory
        self._statement_timeout_ms = statement_timeout_ms
        self._offline_after_seconds = offline_after_seconds

    def snapshot(self, *, now: datetime | None = None) -> dict[str, object]:
        observed_at = _as_utc(now)
        with self._session_factory.begin() as session:
            self._set_statement_timeout(session)
            settings = self._require_settings(session)
            vehicles = self._vehicle_rows(session, observed_at)
            workers = self._worker_rows(session, observed_at)
            queues = self._queue_counts(session)
            active_run = self._active_run(session, observed_at)
            map_state = self._map_state(session)
            errors = self._recent_errors(session, limit=10)

        attention = self._attention_vehicles(
            vehicles,
            stale_after_seconds=settings.stale_vehicle_alert_seconds,
            limit=20,
        )
        return self._serialize_snapshot(
            observed_at=observed_at,
            settings=settings,
            vehicles=vehicles,
            workers=workers,
            queues=queues,
            active_run=active_run,
            map_state=map_state,
            errors=errors,
            attention=attention,
        )

    def _set_statement_timeout(self, session: Session) -> None:
        session.scalar(
            select(
                func.set_config(
                    "statement_timeout",
                    f"{self._statement_timeout_ms}ms",
                    True,
                )
            )
        )

    @staticmethod
    def _require_settings(session: Session) -> AutomationSettings:
        settings = session.get(AutomationSettings, 1)
        if settings is None:
            raise RuntimeError("Automation settings are not initialized")
        return settings

    @staticmethod
    def _vehicle_rows(session: Session, now: datetime) -> list[dict[str, Any]]:
        rows = session.execute(
            select(Vehicle, VehicleSyncState, VehicleLatestPosition)
            .outerjoin(VehicleSyncState, VehicleSyncState.vehicle_id == Vehicle.id)
            .outerjoin(
                VehicleLatestPosition,
                VehicleLatestPosition.vehicle_id == Vehicle.id,
            )
            .where(Vehicle.is_active)
            .order_by(Vehicle.plate_number)
        ).all()
        return [
            {
                "vehicle_id": int(vehicle.id),
                "plate_number": vehicle.plate_number,
                "sync_status": (
                    _enum_value(sync.status) if sync is not None else "idle"
                ),
                "sync_age_seconds": _age_seconds(
                    now,

---

# web/src/features/dashboard/dashboard-page.tsx L51-81
export function DashboardPage() {
  const state = useDashboard();

  if (state.initialLoading) {
    return <StatusMessage kind="loading" title="Đang tải Dashboard" />;
  }
  if (!state.snapshot) {
    return (
      <StatusMessage
        kind="error"
        title="Không thể tải Dashboard"
        message={state.error?.message}
        onRetry={state.refresh}
      />
    );
  }

  return (
    <section className="dashboard-page" aria-labelledby="dashboard-title">
      <DashboardHeader state={state} />
      {state.stale ? (
        <div className="dashboard-stale-banner" role="status">
          <strong>Dữ liệu có thể đã cũ</strong>
          <span>{state.error?.message ?? "Lần làm mới gần nhất chưa thành công."}</span>
        </div>
      ) : null}
      <DashboardSummary snapshot={state.snapshot} />
      <DashboardTables snapshot={state.snapshot} />
    </section>
  );
}

---

# src/gps_density/dashboard/policy.py L44-59
def attention_reason(
    sync_status: str,
    sync_age_seconds: int | None,
    gps_age_seconds: int | None,
    *,
    stale_after_seconds: int,
) -> AttentionReason | None:
    if sync_status == "retry":
        return "retry"
    if gps_age_seconds is None:
        return "without_gps"
    if sync_age_seconds is None or sync_age_seconds > stale_after_seconds:
        return "stale"
    if sync_status == "due":
        return "due"
    return None

---

# web/src/features/dashboard/dashboard-formatters.ts L14-34
export function formatDuration(seconds: number | null): string {
  if (seconds === null || !Number.isFinite(seconds)) {
    return "Chưa có dữ liệu";
  }
  const totalSeconds = Math.max(0, Math.round(seconds));
  const hours = Math.floor(totalSeconds / 3_600);
  const minutes = Math.floor((totalSeconds % 3_600) / 60);
  const remainingSeconds = totalSeconds % 60;
  const parts: string[] = [];
  if (hours > 0) {
    parts.push(`${hours} giờ`);
  }
  if (minutes > 0) {
    parts.push(`${minutes} phút`);
  }
  if (remainingSeconds > 0 || parts.length === 0) {
    parts.push(`${remainingSeconds} giây`);
  }
  return parts.join(" ");
}


---

# src/gps_density/dashboard/queries.py L93-121
    def _vehicle_rows(session: Session, now: datetime) -> list[dict[str, Any]]:
        rows = session.execute(
            select(Vehicle, VehicleSyncState, VehicleLatestPosition)
            .outerjoin(VehicleSyncState, VehicleSyncState.vehicle_id == Vehicle.id)
            .outerjoin(
                VehicleLatestPosition,
                VehicleLatestPosition.vehicle_id == Vehicle.id,
            )
            .where(Vehicle.is_active)
            .order_by(Vehicle.plate_number)
        ).all()
        return [
            {
                "vehicle_id": int(vehicle.id),
                "plate_number": vehicle.plate_number,
                "sync_status": (
                    _enum_value(sync.status) if sync is not None else "idle"
                ),
                "sync_age_seconds": _age_seconds(
                    now,
                    sync.last_succeeded_at if sync is not None else None,
                ),
                "gps_age_seconds": _age_seconds(
                    now,
                    position.gps_time if position is not None else None,
                ),
            }
            for vehicle, sync, position in rows
        ]

---

# web/src/features/dashboard/dashboard-formatters.ts L43-50
export function formatDateTime(value: string | null): string {
  if (!value) {
    return "-";
  }
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "-" : DATE_TIME_FORMATTER.format(date);
}


---

# src/gps_density/operations/types.py L14-19
class VehicleSyncStatus(StrEnum):
    IDLE = "idle"
    DUE = "due"
    RUNNING = "running"
    RETRY = "retry"
    PAUSED = "paused"

---

# src/gps_density/operations/router.py L106-107
    def live_vehicles() -> dict[str, object]:
        return queries.live_vehicles()
````


## s_aeeb4bd42c60068e — T09

**Câu hỏi:** Trace creating a new role through the API, from the HTTP endpoint down to the audit event being written.

**Ý gold (5):**

1. create_roles_router.create_role
2. → _run_role_operation (runs the lambda, maps domain errors)
3. → RoleService.create_role (validates name/description, dedupes permission keys)
4. → RoleRepository.create_role (checks permissions, inserts Role and RolePermission rows)
5. → RoleRepository._add_audit with action 'role.create'.

**Ngữ cảnh:**

````text
# src/gps_density/roles/router.py L150-176
    def list_audit_events(
        principal: Annotated[
            Principal, Depends(require_permission("audit.view"))
        ],
        actor_user_id: UUID | None = None,
        action: str | None = Query(default=None, max_length=100),
        from_at: datetime | None = Query(default=None, alias="from"),
        to_at: datetime | None = Query(default=None, alias="to"),
        page: int = Query(default=1, ge=1),
        page_size: int = Query(default=20, ge=1, le=100),
    ) -> AuditEventListResponse:
        result = _run_role_operation(
            lambda: role_service.list_audit_events(
                actor_user_id=actor_user_id,
                action=action,
                from_at=from_at,
                to_at=to_at,
                page=page,
                page_size=page_size,
            )
        )
        return AuditEventListResponse(
            items=tuple(_audit_response(item) for item in result.items),
            total=result.total,
            page=result.page,
            page_size=result.page_size,
        )

---

# src/gps_density/roles/router.py L202-214
def _audit_response(event: AuditEventView) -> AuditEventResponse:
    return AuditEventResponse(
        id=event.id,
        actor_user_id=event.actor_user_id,
        action=event.action,
        target_type=event.target_type,
        target_id=event.target_id,
        result=event.result,
        request_id=event.request_id,
        ip_address=event.ip_address,
        changes=event.changes,
        created_at=event.created_at,
    )

---

# src/gps_density/roles/repository.py L64-74
class AuditEventView:
    id: int
    actor_user_id: UUID | None
    action: str
    target_type: str
    target_id: str
    result: str
    request_id: str | None
    ip_address: str | None
    changes: dict[str, object]
    created_at: datetime

---

# src/gps_density/roles/repository.py L360-381
    def _add_audit(
        session: Session,
        *,
        actor_id: UUID,
        action: str,
        role_id: UUID,
        changes: dict[str, object],
        now: datetime,
    ) -> None:
        session.add(
            SecurityAuditEvent(
                actor_user_id=actor_id,
                action=action,
                target_type="role",
                target_id=str(role_id),
                result="success",
                request_id=None,
                ip_address=None,
                changes_json=sanitize_audit_changes(changes),
                created_at=now,
            )
        )

---

# src/gps_density/roles/service.py L31-48
    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        return self._repository.list_audit_events(
            actor_user_id=actor_user_id,
            action=action,
            from_at=from_at,
            to_at=to_at,
            page=page,
            page_size=page_size,
        )

---

# src/gps_density/roles/schemas.py L53-63
class AuditEventResponse(BaseModel):
    id: int
    actor_user_id: UUID | None
    action: str
    target_type: str
    target_id: str
    result: str
    request_id: str | None
    ip_address: str | None
    changes: dict[str, object]
    created_at: datetime

---

# src/gps_density/roles/repository.py L122-176
    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        if page < 1 or not 1 <= page_size <= 100:
            raise RoleValidationError("AUDIT_PAGINATION_INVALID")
        conditions = []
        if actor_user_id is not None:
            conditions.append(
                SecurityAuditEvent.actor_user_id == actor_user_id
            )
        if action:
            conditions.append(SecurityAuditEvent.action == action.strip())
        if from_at is not None:
            conditions.append(SecurityAuditEvent.created_at >= from_at)
        if to_at is not None:
            conditions.append(SecurityAuditEvent.created_at <= to_at)
        with self._session_factory() as session:
            total = session.scalar(
                select(func.count())
                .select_from(SecurityAuditEvent)
                .where(*conditions)
            )
            rows = session.scalars(
                select(SecurityAuditEvent)
                .where(*conditions)
                .order_by(
                    SecurityAuditEvent.created_at.desc(),
                    SecurityAuditEvent.id.desc(),
                )
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
            items = tuple(
                AuditEventView(
                    id=row.id,
                    actor_user_id=row.actor_user_id,
                    action=row.action,
                    target_type=row.target_type,
                    target_id=row.target_id,
                    result=row.result,
                    request_id=row.request_id,
                    ip_address=row.ip_address,
                    changes=dict(row.changes_json),
                    created_at=row.created_at,
                )
                for row in rows
            )
        return Page(items, int(total or 0), page, page_size)

---

# src/gps_density/roles/schemas.py L66-70
class AuditEventListResponse(BaseModel):
    items: tuple[AuditEventResponse, ...]
    total: int
    page: int
    page_size: int

---

# src/gps_density/roles/service.py L12-91
class RoleService:
    def __init__(
        self,
        repository: RoleRepository,
        *,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._now = now or (lambda: datetime.now(timezone.utc))

    def list_roles(self) -> tuple[RoleSummary, ...]:
        return self._repository.list_roles()

    def get_role(self, role_id: UUID) -> RoleDetail | None:
        return self._repository.get_role(role_id)

    def list_permissions(self) -> tuple[PermissionView, ...]:
        return self._repository.list_permissions()

    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        return self._repository.list_audit_events(
            actor_user_id=actor_user_id,
            action=action,
            from_at=from_at,
            to_at=to_at,
            page=page,
            page_size=page_size,
        )

    def create_role(
        self,
        *,
        actor_id: UUID,
        name: str,
        description: str,
        permission_keys: tuple[str, ...],
    ) -> RoleDetail:
        clean_name, normalized_name, clean_description = self._validated_text(
            name, description
        )
        keys = self._unique_permission_keys(permission_keys)
        return self._repository.create_role(
            actor_id=actor_id,
            name=clean_name,
            normalized_name=normalized_name,
            description=clean_description,
            permission_keys=keys,
            now=self._now(),
        )

    def update_role(
        self,
        *,
        actor_id: UUID,
        role_id: UUID,
        name: str,
        description: str,
        permission_keys: tuple[str, ...],
        expected_version: int,
    ) -> RoleDetail:
        if expected_version < 1:
            raise RoleValidationError("ROLE_VERSION_INVALID")
        clean_name, normalized_name, clean_description = self._validated_text(
            name, description
        )
        keys = self._unique_permission_keys(permission_keys)
        return self._repository.update_role(
            actor_id=actor_id,
            role_id=role_id,
            name=clean_name,
            normalized_name=normalized_name,

---

# src/gps_density/iam/models.py L144-162
class SecurityAuditEvent(Base):
    __tablename__ = "security_audit_events"
    __table_args__ = (
        Index("ix_security_audit_events_created", "created_at", "id"),
        Index("ix_security_audit_events_actor", "actor_user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    actor_user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    target_type: Mapped[str] = mapped_column(String(100), nullable=False)
    target_id: Mapped[str] = mapped_column(String(100), nullable=False)
    result: Mapped[str] = mapped_column(String(50), nullable=False)
    request_id: Mapped[str | None] = mapped_column(String(100))
    ip_address: Mapped[str | None] = mapped_column(String(45))
    changes_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

---

# src/gps_density/roles/router.py L217-230
def _run_role_operation(operation):
    try:
        return operation()
    except RoleDomainError as error:
        message = ERROR_MESSAGES.get(error.code, "Yêu cầu role không hợp lệ.")
        if isinstance(error, RoleConflict):
            status_code = 409
        elif error.code == "ROLE_NOT_FOUND":
            status_code = 404
        elif isinstance(error, RoleValidationError):
            status_code = 422
        else:
            status_code = 400
        raise ApiError(status_code, error.code, message) from None

---

# src/gps_density/roles/repository.py L178-224
    def create_role(
        self,
        *,
        actor_id: UUID,
        name: str,
        normalized_name: str,
        description: str,
        permission_keys: tuple[str, ...],
        now: datetime,
    ) -> RoleDetail:
        try:
            with self._session_factory.begin() as session:
                self._require_permissions(session, permission_keys)
                role = Role(
                    id=uuid4(),
                    name=name,
                    normalized_name=normalized_name,
                    description=description,
                    is_system=False,
                    version=1,
                    created_at=now,
                    updated_at=now,
                )
                session.add(role)
                session.flush()
                self._replace_permissions(
                    session,
                    role.id,
                    permission_keys,
                    actor_id=actor_id,
                    now=now,
                )
                self._add_audit(
                    session,
                    actor_id=actor_id,
                    action="role.create",
                    role_id=role.id,
                    changes={
                        "name": name,
                        "permission_keys": list(permission_keys),
                    },
                    now=now,
                )
                session.flush()
                return self._role_detail(session, role)
        except IntegrityError as error:
            self._raise_integrity(error)

---

# src/gps_density/iam/audit.py L13-20
def sanitize_audit_changes(
    value: Mapping[str, object],
) -> dict[str, object]:
    return {
        key: sanitize_audit_value(item)
        for key, item in value.items()
        if not SENSITIVE_AUDIT_KEYS.search(key)
    }

---

# src/gps_density/accounts/repository.py L41-45
class Page(Generic[T]):
    items: tuple[T, ...]
    total: int
    page: int
    page_size: int

---

# src/gps_density/roles/repository.py L59-60
class RoleDetail(RoleSummary):
    permissions: tuple[PermissionView, ...]
````


## s_e9b2134623486acf — L01

**Câu hỏi:** Where is the HMAC-SHA256 hashing of opaque tokens with a server-side pepper implemented?

**Ý gold (1):**

1. core/security.py hash_token: hmac.new(pepper, raw_token, sha256).hexdigest().

**Ngữ cảnh:**

````text
# src/gps_density/core/security.py L62-67
def hash_token(raw_token: str, pepper: str) -> str:
    return hmac.new(
        pepper.encode("utf-8"),
        raw_token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

---

# src/gps_density/core/security.py L58-59
def generate_opaque_token() -> str:
    return secrets.token_urlsafe(32)

---

# src/gps_density/auth/service.py L181-182
    def _token_hash(self, raw_token: str) -> str:
        return hash_token(raw_token, self._settings.token_pepper)

---

# src/gps_density/auth/rate_limit.py L22-24
    def identity_hash(self, ip_address: str | None) -> str:
        identity = ip_address.strip() if ip_address else "unknown"
        return hash_token(f"login-ip:{identity}", self._settings.token_pepper)

---

# src/gps_density/operations/command_repository.py L148-157
def canonical_request_hash(action: str, payload: Mapping[str, object]) -> str:
    canonical = json.dumps(
        {"action": action, "payload": payload},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
        default=_json_default,
    )
    return sha256(canonical.encode("utf-8")).hexdigest()

---

# src/gps_density/accounts/service.py L124-133
    def activate(self, *, raw_token: str) -> None:
        if not raw_token:
            raise AccountFailure(
                "ACCOUNT_ACTIVATION_INVALID",
                "Liên kết kích hoạt không hợp lệ hoặc đã hết hạn.",
            )
        self._repository.activate_by_token(
            token_hash=hash_token(raw_token, self._token_pepper),
            now=self._now(),
        )

---

# src/gps_density/auth/router.py L80-88
    def csrf_token(
        response: Response,
        token: str | None = Cookie(default=None, alias=CSRF_COOKIE),
    ) -> CsrfTokenResponse:
        if not token:
            token = generate_opaque_token()
            _set_csrf_cookie(response, token, settings)
        response.headers["Cache-Control"] = "no-store"
        return CsrfTokenResponse(csrf_token=token)

---

# src/gps_density/accounts/service.py L135-148
    def resend_activation(self, *, actor_id: UUID, user_id: UUID) -> None:
        now = self._now()
        raw_token = generate_opaque_token()
        self._repository.resend_activation(
            actor_id=actor_id,
            user_id=user_id,
            token_hash=hash_token(raw_token, self._token_pepper),
            token_expires_at=now
            + timedelta(hours=self._activation_ttl_hours),
            encrypted_payload=self._codec.encrypt(
                {"activation_token": raw_token}
            ),
            now=now,
        )

---

# src/gps_density/auth/rate_limit.py L26-70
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

---

# src/gps_density/auth/service.py L128-164
    def refresh(self, refresh_token: str) -> TokenPair:
        now = self._clock()
        new_access_token = generate_opaque_token()
        new_refresh_token = generate_opaque_token()
        result = self._repository.rotate_refresh(
            self._token_hash(refresh_token),
            new_access_token_hash=self._token_hash(new_access_token),
            new_refresh_token_hash=self._token_hash(new_refresh_token),
            now=now,
            access_ttl_seconds=self._settings.access_ttl_seconds,
            refresh_idle_ttl_seconds=self._settings.refresh_idle_ttl_seconds,
        )
        if result.status == "reused":
            raise AuthFailure(
                "AUTH_REFRESH_REUSED",
                "Refresh token đã được sử dụng lại; phiên đăng nhập đã bị thu hồi.",
                401,
            )
        if result.status == "expired":
            raise AuthFailure(
                "AUTH_REFRESH_EXPIRED",
                "Phiên đăng nhập đã hết hạn.",
                401,
            )
        if result.status != "rotated" or result.session is None:
            raise AuthFailure(
                "AUTH_REFRESH_INVALID",
                "Refresh token không hợp lệ.",
                401,
            )
        return TokenPair(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            access_expires_at=result.session.access_expires_at,
            refresh_expires_at=result.session.refresh_expires_at,
            principal=self._principal(result.session.identity),
        )

---

# src/gps_density/auth/service.py L64-126
    def login(
        self,
        email: str,
        password: str,
        *,
        client: ClientContext,
    ) -> TokenPair:
        now = self._clock()
        try:
            normalized_email = normalize_email(email)
        except ValueError:
            self._raise_invalid_credentials()

        user = self._repository.find_user_for_login(normalized_email)
        password_matches = user is not None and verify_password(
            password, user.password_hash
        )
        account_can_login = (
            user is not None
            and user.status is UserStatus.ACTIVE
            and (user.locked_until is None or user.locked_until <= now)
        )
        if not password_matches or not account_can_login:
            if (
                user is not None
                and user.status is UserStatus.ACTIVE
                and not password_matches
                and (user.locked_until is None or user.locked_until <= now)
            ):
                self._repository.record_login_failure(
                    user.id,
                    now=now,
                    window_seconds=self._settings.login_window_seconds,
                    max_failures=self._settings.login_max_failures,
                    lock_seconds=self._settings.login_lock_seconds,
                )
            self._raise_invalid_credentials()

        assert user is not None
        access_token = generate_opaque_token()
        refresh_token = generate_opaque_token()
        session = self._repository.create_session(
            user.id,
            access_token_hash=self._token_hash(access_token),
            refresh_token_hash=self._token_hash(refresh_token),
            now=now,
            access_ttl_seconds=self._settings.access_ttl_seconds,
            refresh_idle_ttl_seconds=self._settings.refresh_idle_ttl_seconds,
            session_absolute_ttl_seconds=(
                self._settings.session_absolute_ttl_seconds
            ),
            ip_address=client.ip_address,
            user_agent=client.user_agent,
        )
        if session is None:
            self._raise_invalid_credentials()
        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            access_expires_at=session.access_expires_at,
            refresh_expires_at=session.refresh_expires_at,
            principal=self._principal(session.identity),
        )

---

# src/gps_density/auth/service.py L52-131
class AuthService:
    def __init__(
        self,
        repository: AuthRepository,
        settings: AuthSettings,
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._settings = settings
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def login(
        self,
        email: str,
        password: str,
        *,
        client: ClientContext,
    ) -> TokenPair:
        now = self._clock()
        try:
            normalized_email = normalize_email(email)
        except ValueError:
            self._raise_invalid_credentials()

        user = self._repository.find_user_for_login(normalized_email)
        password_matches = user is not None and verify_password(
            password, user.password_hash
        )
        account_can_login = (
            user is not None
            and user.status is UserStatus.ACTIVE
            and (user.locked_until is None or user.locked_until <= now)
        )
        if not password_matches or not account_can_login:
            if (
                user is not None
                and user.status is UserStatus.ACTIVE
                and not password_matches
                and (user.locked_until is None or user.locked_until <= now)
            ):
                self._repository.record_login_failure(
                    user.id,
                    now=now,
                    window_seconds=self._settings.login_window_seconds,
                    max_failures=self._settings.login_max_failures,
                    lock_seconds=self._settings.login_lock_seconds,
                )
            self._raise_invalid_credentials()

        assert user is not None
        access_token = generate_opaque_token()
        refresh_token = generate_opaque_token()
        session = self._repository.create_session(
            user.id,
            access_token_hash=self._token_hash(access_token),
            refresh_token_hash=self._token_hash(refresh_token),
            now=now,
            access_ttl_seconds=self._settings.access_ttl_seconds,
            refresh_idle_ttl_seconds=self._settings.refresh_idle_ttl_seconds,
            session_absolute_ttl_seconds=(
                self._settings.session_absolute_ttl_seconds
            ),
            ip_address=client.ip_address,
            user_agent=client.user_agent,
        )
        if session is None:
            self._raise_invalid_credentials()
        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            access_expires_at=session.access_expires_at,
            refresh_expires_at=session.refresh_expires_at,
            principal=self._principal(session.identity),
        )

    def refresh(self, refresh_token: str) -> TokenPair:
        now = self._clock()
        new_access_token = generate_opaque_token()
        new_refresh_token = generate_opaque_token()

---

# src/gps_density/core/security.py L46-48
def hash_password(value: str) -> str:
    validate_password(value)
    return _PASSWORD_HASHER.hash(value)

---

# src/gps_density/core/security.py L51-55
def verify_password(value: str, encoded: str) -> bool:
    try:
        return _PASSWORD_HASHER.verify(encoded, value)
    except (InvalidHashError, VerificationError):
        return False

---

# src/gps_density/auth/schemas.py L31-32
class CsrfTokenResponse(BaseModel):
    csrf_token: str
````


## s_737029bc68abef0d — T03

**Câu hỏi:** In the web app, how does a 401 response to a GET request lead to a call to the backend refresh endpoint and a retry of the original request? Trace from the shared request function to the backend endpoint that handles the refresh.

**Ý gold (6):**

1. apiRequest gets a 401 for a GET/HEAD on a non-exempt path
2. → refreshSession (shares one in-flight promise)
3. → performRefresh
4. → send POSTs /api/v1/auth/refresh
5. → backend create_auth_router.refresh (delegates to AuthService.refresh and sets new cookies)
6. → if the refresh succeeded, apiRequest calls send again to retry the original request once.

**Ngữ cảnh:**

````text
# web/src/lib/api-client.ts L144-155
async function performRefresh(): Promise<boolean> {
  try {
    const response = await send(REFRESH_PATH, { method: "POST" });
    if (response.status === 401) {
      clearCsrfToken();
    }
    return response.ok;
  } catch {
    return false;
  }
}


---

# web/src/features/operations/status/map-refresh-modal.tsx L24-34
function apiErrorMessage(error: unknown): string {
  if (!(error instanceof ApiClientError)) {
    return "Không thể gửi yêu cầu. Vui lòng thử lại.";
  }
  const prefix = error.status === 409 ? "Xung đột: " : "";
  const requestId = error.status === 503 && error.requestId
    ? ` Mã yêu cầu: ${error.requestId}.`
    : "";
  return `${prefix}${error.message}${requestId}`;
}


---

# web/src/features/auth/auth-api.ts L25-28
export function refresh() {
  return apiRequest<AuthResponse>(`${AUTH_ROOT}/refresh`, { method: "POST" });
}


---

# web/src/lib/api-client.ts L62-90
export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  let response = await send(path, options);

  const method = (options.method ?? "GET").toUpperCase();
  if (
    response.status === 401
    && REFRESHABLE_METHODS.has(method)
    && !REFRESH_EXEMPT_PATHS.has(path)
  ) {
    const refreshed = await refreshSession();
    if (refreshed) {
      response = await send(path, options);
    }
  }

  if (!response.ok) {
    throw await toApiError(response);
  }

  if (response.status === 204 || !isJsonResponse(response)) {
    return undefined as T;
  }

  return (await response.json()) as T;
}


---

# src/gps_density/auth/router.py L51-67
    def refresh(
        request: Request,
        response: Response,
        refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE),
    ) -> AuthResponse:
        if not refresh_token:
            raise ApiError(401, "AUTH_REFRESH_INVALID", "Refresh token không hợp lệ.")
        pair = _run_auth_operation(
            lambda: _auth_service(request).refresh(refresh_token)
        )
        _set_auth_cookies(
            response,
            pair,
            settings,
            csrf_token=request.cookies.get(CSRF_COOKIE),
        )
        return _auth_response(pair)

---

# web/src/lib/api-client.ts L135-143
async function refreshSession(): Promise<boolean> {
  if (!refreshInFlight) {
    refreshInFlight = performRefresh().finally(() => {
      refreshInFlight = null;
    });
  }
  return refreshInFlight;
}


---

# web/src/lib/api-client.ts L91-108
async function send(path: string, options: RequestInit): Promise<Response> {
  try {
    return await fetch(buildApiUrl(path), await buildRequestInit(path, options));
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw error;
    }
    if (error instanceof ApiClientError) {
      throw error;
    }
    throw new ApiClientError(
      0,
      "NETWORK_ERROR",
      "Không thể kết nối tới máy chủ.",
    );
  }
}


---

# web/src/features/operations/status/map-refresh-modal.tsx L35-114
export function MapRefreshModal({ onClose, onSucceeded }: MapRefreshModalProps) {
  const [scope, setScope] = useState<OperationScope>("all_active");
  const [fromDate, setFromDate] = useState(today);
  const [toDate, setToDate] = useState(today);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(0);
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [vehicleTotal, setVehicleTotal] = useState(0);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [loadingVehicles, setLoadingVehicles] = useState(false);
  const [vehicleLoadError, setVehicleLoadError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [completed, setCompleted] = useState(false);
  const submitLock = useRef(false);

  useEffect(() => {
    if (scope !== "selected") {
      return undefined;
    }

    const controller = new AbortController();
    setLoadingVehicles(true);
    setVehicleLoadError(null);
    void operationsApi
      .listVehicles(
        {
          search,
          active: true,
          limit: PAGE_SIZE,
          offset: page * PAGE_SIZE,
        },
        controller.signal,
      )
      .then((response) => {
        setVehicles(response.items);
        setVehicleTotal(response.total);
      })
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === "AbortError") {
          return;
        }
        setVehicleLoadError(
          error instanceof Error ? error.message : "Không thể tải danh sách xe.",
        );
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoadingVehicles(false);
        }
      });

    return () => controller.abort();
  }, [page, scope, search]);

  const validate = (): FieldErrors => {
    const errors: FieldErrors = {};
    if (!fromDate || !toDate) {
      errors.dates = "Vui lòng chọn đủ khoảng ngày.";
    } else {
      const from = new Date(`${fromDate}T00:00:00Z`).getTime();
      const to = new Date(`${toDate}T00:00:00Z`).getTime();
      if (from > to) {
        errors.dates = "Từ ngày không được sau đến ngày.";
      } else if (Math.floor((to - from) / DAY_MS) + 1 > 366) {
        errors.dates = "Khoảng ngày không được vượt quá 366 ngày.";
      }
    }
    if (scope === "selected" && selectedIds.length === 0) {
      errors.vehicles = "Vui lòng chọn ít nhất một xe.";
    }
    return errors;
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (submitLock.current || completed) {
      return;
    }

---

# web/src/features/dashboard/dashboard-api.ts L5-7
export function getDashboard(signal?: AbortSignal): Promise<DashboardSnapshot> {
  return apiRequest("/api/v1/dashboard", { signal });
}

---

# web/src/lib/api-client.ts L214-245
async function toApiError(response: Response): Promise<ApiClientError> {
  if (isJsonResponse(response)) {
    try {
      const payload = (await response.json()) as ApiErrorPayload;
      const code = payload.error?.code;
      const message = payload.error?.message;
      const requestId = payload.error?.request_id;
      const details = payload.error?.details;

      if (typeof code === "string" && typeof message === "string") {
        return new ApiClientError(
          response.status,
          code,
          message,
          typeof requestId === "string" ? requestId : null,
          details !== null && typeof details === "object" && !Array.isArray(details)
            ? details as Record<string, unknown>
            : null,
        );
      }
    } catch {
      // Fall through to the safe generic error below.
    }
  }

  return new ApiClientError(
    response.status,
    "API_REQUEST_FAILED",
    "Yêu cầu không thể hoàn tất.",
  );
}


---

# web/src/features/auth/auth-api.ts L21-24
export function me() {
  return apiRequest<CurrentUserResponse>(`${AUTH_ROOT}/me`);
}


---

# web/src/lib/api-client.ts L173-176
export function clearCsrfToken(): void {
  csrfToken = null;
}


---

# web/src/features/admin/admin-api.ts L112-117
export function listPermissions(
  signal?: AbortSignal,
): Promise<PermissionListResponse> {
  return apiRequest("/api/v1/permissions", { signal });
}


---

# src/gps_density/auth/router.py L223-224
def _auth_service(request: Request) -> AuthService:
    return request.app.state.auth_service

---

# web/src/lib/api-client.ts L246-248
function isJsonResponse(response: Response): boolean {
  return response.headers.get("Content-Type")?.includes("application/json") ?? false;
}

---

# src/gps_density/auth/router.py L206-210
def _auth_response(pair: TokenPair) -> AuthResponse:
    return AuthResponse(
        user=_user_response(pair.principal),
        access_expires_at=pair.access_expires_at,
    )

---

# src/gps_density/auth/router.py L132-163
def _set_auth_cookies(
    response: Response,
    pair: TokenPair,
    settings: AuthSettings,
    *,
    csrf_token: str | None = None,
) -> None:
    common = {
        "secure": settings.cookie_secure,
        "samesite": "lax",
    }
    response.set_cookie(
        ACCESS_COOKIE,
        pair.access_token,
        max_age=settings.access_ttl_seconds,
        path="/api",
        httponly=True,
        **common,
    )
    response.set_cookie(
        REFRESH_COOKIE,
        pair.refresh_token,
        max_age=settings.refresh_idle_ttl_seconds,
        path="/api/v1/auth",
        httponly=True,
        **common,
    )
    _set_csrf_cookie(
        response,
        csrf_token or generate_opaque_token(),
        settings,
    )

---

# web/src/lib/api-client.ts L177-213
async function fetchCsrfToken(): Promise<string> {
  let response: Response;
  try {
    response = await fetch(buildApiUrl(CSRF_PATH), {
      method: "GET",
      headers: { Accept: "application/json" },
      credentials: "include",
    });
  } catch {
    throw new ApiClientError(
      0,
      "NETWORK_ERROR",
      "Không thể kết nối tới máy chủ.",
    );
  }
  if (!response.ok) {
    throw await toApiError(response);
  }
  if (!isJsonResponse(response)) {
    throw new ApiClientError(
      response.status,
      "API_RESPONSE_INVALID",
      "Máy chủ trả dữ liệu không hợp lệ.",
    );
  }

  const payload = (await response.json()) as CsrfTokenPayload;
  if (typeof payload.csrf_token !== "string" || !payload.csrf_token) {
    throw new ApiClientError(
      response.status,
      "API_RESPONSE_INVALID",
      "Máy chủ trả dữ liệu không hợp lệ.",
    );
  }
  return payload.csrf_token;
}


---

# src/gps_density/auth/router.py L261-265
def _run_auth_operation(operation):
    try:
        return operation()
    except AuthFailure as error:
        raise ApiError(error.status_code, error.code, error.message) from None

---

# web/src/features/admin/admin-api.ts L105-111
export function getRole(
  roleId: string,
  signal?: AbortSignal,
): Promise<RoleDetail> {
  return apiRequest(`/api/v1/roles/${roleId}`, { signal });
}


---

# web/src/features/admin/admin-api.ts L101-104
export function listRoles(signal?: AbortSignal): Promise<RoleListResponse> {
  return apiRequest("/api/v1/roles", { signal });
}


---

# src/gps_density/api/errors.py L11-23
class ApiError(RuntimeError):
    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: Mapping[str, object] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = dict(details) if details is not None else None

---

# web/src/features/admin/admin-api.ts L33-39
export function listAccounts(
  filters: AccountFilters,
  signal?: AbortSignal,
): Promise<AccountListResponse> {
  return apiRequest(buildAccountQuery(filters), { signal });
}


---

# web/src/features/admin/admin-api.ts L95-100
export function revokeAccountSessions(accountId: string): Promise<void> {
  return apiRequest(`/api/v1/accounts/${accountId}/sessions/revoke`, {
    method: "POST",
  });
}


---

# web/src/features/auth/auth-api.ts L41-46
export function activate(token: string) {
  return apiRequest<void>(`${AUTH_ROOT}/activate`, {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

---

# web/src/features/auth/auth-api.ts L29-40
export async function logout() {
  try {
    await apiRequest<void>(`${AUTH_ROOT}/logout`, { method: "POST" });
  } catch (error) {
    if (error instanceof ApiClientError && error.status === 401) {
      clearCsrfToken();
    }
    throw error;
  }
  clearCsrfToken();
}


---

# web/src/features/admin/admin-api.ts L83-88
export function activateAccount(accountId: string): Promise<void> {
  return apiRequest(`/api/v1/accounts/${accountId}/activate`, {
    method: "POST",
  });
}

````


## s_e8af91b1ae611cd0 — H18

**Câu hỏi:** How does the frontend's operations polling hook react when the live-update connection status switches to fallback mode?

**Ý gold (4):**

1. useOperationsPolling has an effect on live.status: when it changes to 'fallback' from a different status it immediately calls the current run() (an immediate refresh).
2. After each request finishes, if the tab is visible and liveStatusRef is still 'fallback', it schedules another run() after intervalMs (default 10 000 ms), and the timer callback runs only if the status is still 'fallback'.
3. Outside fallback no interval polling happens
4. it refreshes only on operationsRevision changes.

**Ngữ cảnh:**

````text
# web/src/app/live-updates.tsx L8-9
export type LiveStatus = "connecting" | "live" | "reconnecting" | "fallback";


---

# web/src/app/live-updates.tsx L10-24
export type LiveUpdates = {
  status: LiveStatus;
  vehiclesRevision: number;
  operationsRevision: number;
};

const OFFLINE: LiveUpdates = {
  status: "fallback",
  vehiclesRevision: 0,
  operationsRevision: 0,
};

export const LiveUpdatesContext = createContext<LiveUpdates>(OFFLINE);
const BACKOFF_MS = [1_000, 2_000, 5_000, 10_000, 30_000];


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

# web/src/features/operations/use-operations-polling.ts L41-120
export function useOperationsPolling<T>(
  load: (signal: AbortSignal) => Promise<T>,
  options: OperationsPollingOptions = {},
): OperationsPollingResult<T> {
  const live = useLiveUpdates();
  const liveStatusRef = useRef(live.status);
  liveStatusRef.current = live.status;
  const previousLiveStatus = useRef(live.status);
  const previousRevision = useRef(live.operationsRevision);
  const {
    enabled = true,
    intervalMs = DEFAULT_INTERVAL_MS,
    refreshKey,
  } = options;
  const loadRef = useRef(load);
  const requestRef = useRef<(() => void) | null>(null);
  const dataRef = useRef<T | null>(null);
  const updatedAtRef = useRef<Date | null>(null);
  const [state, setState] = useState<OperationsPollingState<T>>({
    status: "loading",
    data: null,
    error: null,
    updatedAt: null,
  });

  useEffect(() => {
    loadRef.current = load;
  }, [load]);

  useEffect(() => {
    if (!enabled) {
      requestRef.current = null;
      return undefined;
    }

    dataRef.current = null;
    updatedAtRef.current = null;
    setState({ status: "loading", data: null, error: null, updatedAt: null });

    let disposed = false;
    let inFlight = false;
    let rerunRequested = false;
    let timerId: ReturnType<typeof setTimeout> | null = null;
    let controller: AbortController | null = null;

    const clearTimer = () => {
      if (timerId !== null) {
        clearTimeout(timerId);
        timerId = null;
      }
    };

    const run = () => {
      if (disposed || document.visibilityState !== "visible") {
        return;
      }
      if (inFlight) {
        rerunRequested = true;
        return;
      }

      clearTimer();
      inFlight = true;
      controller = new AbortController();

      if (dataRef.current !== null && updatedAtRef.current !== null) {
        setState({
          status: "refreshing",
          data: dataRef.current,
          error: null,
          updatedAt: updatedAtRef.current,
        });
      } else {
        setState({ status: "loading", data: null, error: null, updatedAt: null });
      }

      void loadRef
        .current(controller.signal)
        .then((data) => {
          if (disposed) {

---

# web/src/features/operations/use-operations-polling.ts L6-12
export type OperationsPollingState<T> =
  | { status: "loading"; data: null; error: null; updatedAt: null }
  | { status: "ready"; data: T; error: null; updatedAt: Date }
  | { status: "refreshing"; data: T; error: null; updatedAt: Date }
  | { status: "stale"; data: T; error: ApiClientError; updatedAt: Date }
  | { status: "error"; data: null; error: ApiClientError; updatedAt: null };


---

# web/src/features/operations/status/operations-status-tab.tsx L52-131
export function OperationsStatusTab() {
  const auth = useAuth();
  const polling = useOperationsPolling(async (signal) => {
    const [overview, workers] = await Promise.all([
      operationsApi.getOverview(signal),
      operationsApi.getWorkers(signal),
    ]);
    return { overview, workers };
  });
  const [controlRequest, setControlRequest] = useState<ControlRequest | null>(null);
  const [controlOverrides, setControlOverrides] = useState<
    Partial<Record<WorkerType, WorkerControl>>
  >({});
  const [controlBusy, setControlBusy] = useState<WorkerType | null>(null);
  const [controlError, setControlError] = useState<string | null>(null);
  const [showFleetSync, setShowFleetSync] = useState(false);
  const [showMapRefresh, setShowMapRefresh] = useState(false);
  const [notification, setNotification] = useState<string | null>(null);

  const overview = polling.data?.overview ?? null;
  const controls = useMemo(() => {
    if (!overview) {
      return null;
    }
    const ingestionOverride = controlOverrides.ingestion;
    const mapOverride = controlOverrides.map;
    return {
      ingestion: ingestionOverride
        && ingestionOverride.version >= overview.worker_controls.ingestion.version
        ? ingestionOverride
        : overview.worker_controls.ingestion,
      map: mapOverride && mapOverride.version >= overview.worker_controls.map.version
        ? mapOverride
        : overview.worker_controls.map,
    };
  }, [controlOverrides, overview]);

  if (polling.status === "loading") {
    return <StatusMessage kind="loading" title="Đang tải trạng thái vận hành..." />;
  }
  if (polling.status === "error") {
    return (
      <StatusMessage
        kind="error"
        title="Không tải được trạng thái vận hành"
        message={polling.error.message}
        onRetry={polling.refresh}
      />
    );
  }
  if (!overview || !controls || !polling.data) {
    return <StatusMessage kind="empty" title="Chưa có dữ liệu vận hành" />;
  }

  const handleControlConfirm = async () => {
    if (!controlRequest || controlBusy) {
      return;
    }
    const current = controls[controlRequest.workerType];
    setControlBusy(controlRequest.workerType);
    setControlError(null);
    try {
      const updated = await operationsApi.setWorkerControl(
        controlRequest.workerType,
        { version: current.version, action: controlRequest.action },
      );
      setControlOverrides((existing) => ({
        ...existing,
        [controlRequest.workerType]: updated,
      }));
      setNotification(
        updated.status === "draining"
          ? "Worker đang hoàn tất công việc trước khi tạm dừng."
          : "Đã cập nhật trạng thái tiếp nhận của worker.",
      );
      setControlRequest(null);
      polling.refresh();
    } catch (error) {
      setControlError(mutationErrorMessage(error));
    } finally {

---

# web/src/app/live-updates.tsx L134-136
export function useLiveUpdates(): LiveUpdates {
  return useContext(LiveUpdatesContext);
}

---

# web/src/features/operations/settings/operations-settings-tab.tsx L9-61
export function OperationsSettingsTab() {
  const auth = useAuth();
  const polling = useOperationsPolling((signal) => operationsApi.getSettings(signal));

  if (polling.status === "loading") {
    return <StatusMessage kind="loading" title="Đang tải thiết lập vận hành..." />;
  }
  if (polling.status === "error") {
    return (
      <StatusMessage
        kind="error"
        title="Không tải được thiết lập vận hành"
        message={polling.error.message}
        onRetry={polling.refresh}
      />
    );
  }
  if (!polling.data) {
    return <StatusMessage kind="empty" title="Chưa có thiết lập vận hành" />;
  }

  return (
    <div className="operations-settings-tab">
      <div className="operations-toolbar operations-settings-toolbar">
        <span>
          Thay đổi có hiệu lực ở vòng scheduler hoặc worker tiếp theo, không cần khởi động lại.
        </span>
        <button
          type="button"
          className="icon-command"
          aria-label="Làm mới thiết lập"
          title="Làm mới thiết lập"
          disabled={polling.status === "refreshing"}
          onClick={polling.refresh}
        ><RefreshCw aria-hidden="true" /></button>
      </div>
      {polling.status === "stale" ? (
        <StatusMessage
          kind="error"
          title="Thiết lập hiển thị có thể đã cũ"
          message={polling.error.message}
          onRetry={polling.refresh}
        />
      ) : null}
      <SettingsForm
        settings={polling.data}
        canUpdate={auth.hasPermission("operations.settings.update")}
        onSaved={() => polling.refresh()}
        onReload={polling.refresh}
      />
    </div>
  );
}

---

# web/src/features/operations/use-operations-polling.ts L25-36
function normalizeError(error: unknown): ApiClientError {
  if (error instanceof ApiClientError) {
    return error;
  }

  return new ApiClientError(
    0,
    "OPERATIONS_POLLING_FAILED",
    error instanceof Error ? error.message : "Không thể tải dữ liệu vận hành.",
  );
}


---

# web/src/features/operations/use-operations-polling.ts L37-40
function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === "AbortError";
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

# web/src/features/operations/operations-types.ts L24-29
export type FleetSyncStatus =
  | "pending"
  | "running"
  | "retry"
  | "completed"
  | "failed";

---

# src/gps_density/api/app.py L146-147
    def health_live() -> dict[str, str]:
        return {"status": "alive"}
````


## s_35b0ae420ee19ce8 — T03

**Câu hỏi:** In the web app, how does a 401 response to a GET request lead to a call to the backend refresh endpoint and a retry of the original request? Trace from the shared request function to the backend endpoint that handles the refresh.

**Ý gold (6):**

1. apiRequest gets a 401 for a GET/HEAD on a non-exempt path
2. → refreshSession (shares one in-flight promise)
3. → performRefresh
4. → send POSTs /api/v1/auth/refresh
5. → backend create_auth_router.refresh (delegates to AuthService.refresh and sets new cookies)
6. → if the refresh succeeded, apiRequest calls send again to retry the original request once.

**Ngữ cảnh:**

````text
# web/src/lib/api-client.ts L144-155
async function performRefresh(): Promise<boolean> {
  try {
    const response = await send(REFRESH_PATH, { method: "POST" });
    if (response.status === 401) {
      clearCsrfToken();
    }
    return response.ok;
  } catch {
    return false;
  }
}


---

# web/src/features/operations/status/map-refresh-modal.tsx L24-34
function apiErrorMessage(error: unknown): string {
  if (!(error instanceof ApiClientError)) {
    return "Không thể gửi yêu cầu. Vui lòng thử lại.";
  }
  const prefix = error.status === 409 ? "Xung đột: " : "";
  const requestId = error.status === 503 && error.requestId
    ? ` Mã yêu cầu: ${error.requestId}.`
    : "";
  return `${prefix}${error.message}${requestId}`;
}


---

# web/src/features/auth/auth-api.ts L25-28
export function refresh() {
  return apiRequest<AuthResponse>(`${AUTH_ROOT}/refresh`, { method: "POST" });
}


---

# web/src/lib/api-client.ts L62-90
export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  let response = await send(path, options);

  const method = (options.method ?? "GET").toUpperCase();
  if (
    response.status === 401
    && REFRESHABLE_METHODS.has(method)
    && !REFRESH_EXEMPT_PATHS.has(path)
  ) {
    const refreshed = await refreshSession();
    if (refreshed) {
      response = await send(path, options);
    }
  }

  if (!response.ok) {
    throw await toApiError(response);
  }

  if (response.status === 204 || !isJsonResponse(response)) {
    return undefined as T;
  }

  return (await response.json()) as T;
}


---

# src/gps_density/auth/router.py L51-67
    def refresh(
        request: Request,
        response: Response,
        refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE),
    ) -> AuthResponse:
        if not refresh_token:
            raise ApiError(401, "AUTH_REFRESH_INVALID", "Refresh token không hợp lệ.")
        pair = _run_auth_operation(
            lambda: _auth_service(request).refresh(refresh_token)
        )
        _set_auth_cookies(
            response,
            pair,
            settings,
            csrf_token=request.cookies.get(CSRF_COOKIE),
        )
        return _auth_response(pair)

---

# src/gps_density/operations/router.py L293-313
    def request_map_refresh(
        payload: MapRefreshRequest,
        request: Request,
        idempotency_key: Annotated[str, Depends(_idempotency_key)],
        principal: Annotated[
            Principal,
            Depends(require_permission("operations.map_refresh.execute")),
        ],
    ) -> MapRefreshCommandResponse:
        state = _run_command(
            lambda: command_service.request_map_refresh(
                actor=_actor(principal),
                request_id=_request_id(request),
                idempotency_key=idempotency_key,
                scope=payload.scope,
                vehicle_ids=payload.vehicle_ids,
                from_date=payload.from_date,
                to_date=payload.to_date,
            )
        )
        return MapRefreshCommandResponse.model_validate(state)

---

# src/gps_density/eupfin/api.py L105-137
    def _request_result(
        self, endpoint: str, *, params: Mapping[str, str] | None = None
    ) -> Any:
        try:
            response = self._client.get(f"{self._base_url}{endpoint}", params=params)
        except httpx.RequestError as error:
            raise RetryableEupfinError(f"Request failed for {endpoint}") from error

        if response.status_code == 429 or response.status_code >= 500:
            raise RetryableEupfinError(
                f"HTTP {response.status_code} from {endpoint}",
                status_code=response.status_code,
                retry_after_seconds=_parse_retry_after(
                    response.headers.get("Retry-After")
                ),
            )
        if response.status_code in (401, 403):
            raise FatalEupfinError(f"HTTP {response.status_code} from {endpoint}")
        if not response.is_success:
            raise JobEupfinError(f"HTTP {response.status_code} from {endpoint}")

        try:
            payload = _require_mapping(response.json())
            status = _required_int(payload, "status")
        except (KeyError, TypeError, ValueError) as error:
            raise JobEupfinError(f"Malformed payload from {endpoint}") from error

        if status == 1:
            try:
                return payload["result"]
            except KeyError as error:
                raise JobEupfinError(f"Malformed payload from {endpoint}") from error
        self._raise_api_status(endpoint, status)

---

# web/src/lib/api-client.ts L135-143
async function refreshSession(): Promise<boolean> {
  if (!refreshInFlight) {
    refreshInFlight = performRefresh().finally(() => {
      refreshInFlight = null;
    });
  }
  return refreshInFlight;
}


---

# src/gps_density/operations/command_repository.py L382-412
    def request_map_refresh(
        self,
        *,
        actor: OperationActor,
        request_id: str,
        idempotency_key: str,
        request_hash: str,
        scope: str,
        vehicle_ids: tuple[int, ...],
        from_date: date,
        to_date: date,
    ) -> MapRefreshCommandState:
        result = self.execute_idempotent(
            actor=actor,
            request_id=request_id,
            action="operations.map_refresh.request",
            idempotency_key=idempotency_key,
            request_hash=request_hash,
            operation=lambda session: self._request_map_refresh(
                session,
                scope=scope,
                requested_vehicle_ids=vehicle_ids,
                from_date=from_date,
                to_date=to_date,
            ),
        )
        return MapRefreshCommandState(
            created_count=int(result.response_body["created_count"]),
            updated_count=int(result.response_body["updated_count"]),
            skipped_count=int(result.response_body["skipped_count"]),
        )

---

# src/gps_density/operations/map_worker.py L41-49
    def retry_map_refresh(
        self,
        queue_id: int,
        worker_instance_id: str,
        error: str,
        *,
        now: datetime,
        next_retry_at: datetime,
    ) -> None: ...

---

# web/src/lib/api-client.ts L42-61
  constructor(
    status: number,
    code: string,
    message: string,
    requestId: string | null = null,
    details: Record<string, unknown> | null = null,
  ) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
    this.details = details;
  }
}

let refreshInFlight: Promise<boolean> | null = null;
let csrfToken: string | null = null;
let csrfInFlight: Promise<string> | null = null;


---

# web/src/features/operations/operations-types.ts L281-285
export type MapRefreshCommandResponse = {
  created_count: number;
  updated_count: number;
  skipped_count: number;
};

---

# src/gps_density/operations/repository.py L1954-1981
    def retry_map_refresh(
        self,
        queue_id: int,
        worker_instance_id: str,
        error: str,
        *,
        now: datetime,
        next_retry_at: datetime,
    ) -> None:
        with self._session_factory.begin() as session:
            queue = self._owned_map_refresh(
                session,
                queue_id,
                worker_instance_id,
            )
            queue.status = MapRefreshStatus.RETRY
            queue.next_retry_at = next_retry_at
            queue.lease_expires_at = None
            queue.worker_instance_id = None
            queue.last_error = self.sanitize_error(error)
            queue.updated_at = now
            self._clear_worker_vehicle(
                session,
                worker_instance_id,
                queue.vehicle_id,
                now,
                processed=False,
            )

---

# src/gps_density/operations/schemas.py L163-166
class MapRefreshCommandResponse(OperationsModel):
    created_count: int
    updated_count: int
    skipped_count: int

---

# web/src/lib/api-client.ts L177-213
async function fetchCsrfToken(): Promise<string> {
  let response: Response;
  try {
    response = await fetch(buildApiUrl(CSRF_PATH), {
      method: "GET",
      headers: { Accept: "application/json" },
      credentials: "include",
    });
  } catch {
    throw new ApiClientError(
      0,
      "NETWORK_ERROR",
      "Không thể kết nối tới máy chủ.",
    );
  }
  if (!response.ok) {
    throw await toApiError(response);
  }
  if (!isJsonResponse(response)) {
    throw new ApiClientError(
      response.status,
      "API_RESPONSE_INVALID",
      "Máy chủ trả dữ liệu không hợp lệ.",
    );
  }

  const payload = (await response.json()) as CsrfTokenPayload;
  if (typeof payload.csrf_token !== "string" || !payload.csrf_token) {
    throw new ApiClientError(
      response.status,
      "API_RESPONSE_INVALID",
      "Máy chủ trả dữ liệu không hợp lệ.",
    );
  }
  return payload.csrf_token;
}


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

# src/gps_density/operations/router.py L245-260
    def retry_failed_run(
        run_id: int,
        request: Request,
        principal: Annotated[
            Principal,
            Depends(require_permission("operations.run.retry")),
        ],
    ) -> RunCommandResponse:
        state = _run_command(
            lambda: command_service.retry_run(
                actor=_actor(principal),
                request_id=_request_id(request),
                run_id=run_id,
            )
        )
        return RunCommandResponse.model_validate(state)

---

# src/gps_density/api/app.py L98-114
    async def unexpected_error(
        request: Request,
        error: Exception,
    ) -> JSONResponse:
        request_id = str(getattr(request.state, "request_id", uuid4()))
        LOGGER.error(
            "Unexpected API error type=%s request_id=%s",
            type(error).__name__,
            request_id,
        )
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Unexpected server error",
                "request_id": request_id,
            },
        )

---

# src/gps_density/api/app.py L83-95
    async def database_error(
        request: Request,
        error: SQLAlchemyError,
    ) -> JSONResponse:
        request_id = str(getattr(request.state, "request_id", uuid4()))
        return JSONResponse(
            status_code=503,
            content=error_body(
                "DATABASE_UNAVAILABLE",
                "Không thể truy cập dữ liệu lúc này.",
                request_id,
            ),
        )

---

# src/gps_density/eupfin/api.py L140-145
    def _raise_api_status(endpoint: str, status: int) -> NoReturn:
        if status == 4:
            raise FatalEupfinError(f"Eupfin status {status} from {endpoint}")
        if status == 2:
            raise RetryableEupfinError(f"Eupfin status {status} from {endpoint}")
        raise JobEupfinError(f"Eupfin status {status} from {endpoint}")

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

# src/gps_density/operations/schemas.py L101-103
class MapRefreshRequest(ScopeRequest):
    from_date: date
    to_date: date

---

# web/src/features/operations/runs/run-detail-page.tsx L30-30
type Action = "cancel" | "retry";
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


## s_6f4bc9e19ea99515 — I18

**Câu hỏi:** If RoleRepository._require_permissions stops validating permission keys, which two methods become exposed to role/permission mismatches being stored?

**Ý gold (1):**

1. RoleRepository.create_role and RoleRepository.update_role, both of which call it before writing RolePermission rows for the submitted keys.

**Ngữ cảnh:**

````text
# src/gps_density/roles/repository.py L323-333
    def _require_permissions(
        session: Session,
        permission_keys: tuple[str, ...],
    ) -> None:
        existing = set(
            session.scalars(
                select(Permission.key).where(Permission.key.in_(permission_keys))
            ).all()
        )
        if existing != set(permission_keys):
            raise RoleValidationError("ROLE_PERMISSION_NOT_FOUND")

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

# src/gps_density/accounts/router.py L300-306
def _require_dynamic_permission(principal: Principal, permission_key: str) -> None:
    if permission_key not in principal.permission_keys:
        raise ApiError(
            403,
            "PERMISSION_DENIED",
            "Bạn không có quyền thực hiện chức năng này.",
        )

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

# src/gps_density/roles/repository.py L336-357
    def _replace_permissions(
        session: Session,
        role_id: UUID,
        permission_keys: tuple[str, ...],
        *,
        actor_id: UUID,
        now: datetime,
    ) -> None:
        session.execute(
            delete(RolePermission).where(RolePermission.role_id == role_id)
        )
        session.add_all(
            [
                RolePermission(
                    role_id=role_id,
                    permission_key=key,
                    assigned_by_id=actor_id,
                    assigned_at=now,
                )
                for key in permission_keys
            ]
        )

---

# src/gps_density/roles/repository.py L32-33
class RoleValidationError(RoleDomainError):
    """Raised when role input references invalid data."""

---

# src/gps_density/roles/repository.py L77-156
class RoleRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_permissions(self) -> tuple[PermissionView, ...]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(Permission).order_by(Permission.sort_order, Permission.key)
            ).all()
            return tuple(self._permission_view(row) for row in rows)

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

    def get_role(self, role_id: UUID) -> RoleDetail | None:
        with self._session_factory() as session:
            role = session.get(Role, role_id)
            if role is None:
                return None
            return self._role_detail(session, role)

    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        if page < 1 or not 1 <= page_size <= 100:
            raise RoleValidationError("AUDIT_PAGINATION_INVALID")
        conditions = []
        if actor_user_id is not None:
            conditions.append(
                SecurityAuditEvent.actor_user_id == actor_user_id
            )
        if action:
            conditions.append(SecurityAuditEvent.action == action.strip())
        if from_at is not None:
            conditions.append(SecurityAuditEvent.created_at >= from_at)
        if to_at is not None:
            conditions.append(SecurityAuditEvent.created_at <= to_at)
        with self._session_factory() as session:
            total = session.scalar(
                select(func.count())
                .select_from(SecurityAuditEvent)
                .where(*conditions)
            )
            rows = session.scalars(
                select(SecurityAuditEvent)
                .where(*conditions)
                .order_by(
                    SecurityAuditEvent.created_at.desc(),
                    SecurityAuditEvent.id.desc(),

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

# src/gps_density/roles/repository.py L226-289
    def update_role(
        self,
        *,
        actor_id: UUID,
        role_id: UUID,
        name: str,
        normalized_name: str,
        description: str,
        permission_keys: tuple[str, ...],
        expected_version: int,
        now: datetime,
    ) -> RoleDetail:
        try:
            with self._session_factory.begin() as session:
                role = session.get(Role, role_id)
                if role is None:
                    raise RoleValidationError("ROLE_NOT_FOUND")
                if role.is_system:
                    raise RoleConflict("ROLE_SYSTEM_IMMUTABLE")
                self._require_permissions(session, permission_keys)
                result = session.execute(
                    update(Role)
                    .where(
                        Role.id == role_id,
                        Role.version == expected_version,
                        Role.is_system.is_(False),
                    )
                    .values(
                        name=name,
                        normalized_name=normalized_name,
                        description=description,
                        version=Role.version + 1,
                        updated_at=now,
                    )
                )
                if result.rowcount != 1:
                    raise RoleConflict("ROLE_VERSION_CONFLICT")
                self._replace_permissions(
                    session,
                    role_id,
                    permission_keys,
                    actor_id=actor_id,
                    now=now,
                )
                self._add_audit(
                    session,
                    actor_id=actor_id,
                    action="role.update",
                    role_id=role_id,
                    changes={
                        "name": name,
                        "permission_keys": list(permission_keys),
                        "version": expected_version + 1,
                    },
                    now=now,
                )
                session.flush()
                updated_role = session.get(Role, role_id)
                if updated_role is None:
                    raise RoleValidationError("ROLE_NOT_FOUND")
                session.refresh(updated_role)
                return self._role_detail(session, updated_role)
        except IntegrityError as error:
            self._raise_integrity(error)

---

# src/gps_density/roles/repository.py L178-224
    def create_role(
        self,
        *,
        actor_id: UUID,
        name: str,
        normalized_name: str,
        description: str,
        permission_keys: tuple[str, ...],
        now: datetime,
    ) -> RoleDetail:
        try:
            with self._session_factory.begin() as session:
                self._require_permissions(session, permission_keys)
                role = Role(
                    id=uuid4(),
                    name=name,
                    normalized_name=normalized_name,
                    description=description,
                    is_system=False,
                    version=1,
                    created_at=now,
                    updated_at=now,
                )
                session.add(role)
                session.flush()
                self._replace_permissions(
                    session,
                    role.id,
                    permission_keys,
                    actor_id=actor_id,
                    now=now,
                )
                self._add_audit(
                    session,
                    actor_id=actor_id,
                    action="role.create",
                    role_id=role.id,
                    changes={
                        "name": name,
                        "permission_keys": list(permission_keys),
                    },
                    now=now,
                )
                session.flush()
                return self._role_detail(session, role)
        except IntegrityError as error:
            self._raise_integrity(error)

---

# src/gps_density/iam/permissions.py L192-193
def permission_keys() -> tuple[str, ...]:
    return tuple(item.key for item in PERMISSIONS)

---

# src/gps_density/roles/repository.py L59-60
class RoleDetail(RoleSummary):
    permissions: tuple[PermissionView, ...]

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

# src/gps_density/roles/repository.py L28-29
class RoleConflict(RoleDomainError):
    """Raised when current role state rejects a mutation."""

---

# src/gps_density/roles/schemas.py L34-35
class RoleDetailResponse(RoleSummaryResponse):
    permission_keys: tuple[str, ...]

---

# src/gps_density/roles/schemas.py L17-19
class PermissionListResponse(BaseModel):
    items: tuple[PermissionResponse, ...]
    total: int
````


## s_2cc7b68fab9ec040 — I15

**Câu hỏi:** If RoleService._unique_permission_keys changes how it dedupes permission keys, which two service methods are affected?

**Ý gold (1):**

1. RoleService.create_role and RoleService.update_role, both of which call it to clean the incoming permission_keys tuple before passing it to the repository.

**Ngữ cảnh:**

````text
# src/gps_density/roles/service.py L116-117
    def _unique_permission_keys(values: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(dict.fromkeys(value.strip() for value in values if value.strip()))

---

# src/gps_density/roles/repository.py L336-357
    def _replace_permissions(
        session: Session,
        role_id: UUID,
        permission_keys: tuple[str, ...],
        *,
        actor_id: UUID,
        now: datetime,
    ) -> None:
        session.execute(
            delete(RolePermission).where(RolePermission.role_id == role_id)
        )
        session.add_all(
            [
                RolePermission(
                    role_id=role_id,
                    permission_key=key,
                    assigned_by_id=actor_id,
                    assigned_at=now,
                )
                for key in permission_keys
            ]
        )

---

# src/gps_density/roles/repository.py L323-333
    def _require_permissions(
        session: Session,
        permission_keys: tuple[str, ...],
    ) -> None:
        existing = set(
            session.scalars(
                select(Permission.key).where(Permission.key.in_(permission_keys))
            ).all()
        )
        if existing != set(permission_keys):
            raise RoleValidationError("ROLE_PERMISSION_NOT_FOUND")

---

# src/gps_density/roles/schemas.py L34-35
class RoleDetailResponse(RoleSummaryResponse):
    permission_keys: tuple[str, ...]

---

# web/src/features/admin/admin-types.ts L66-69
export type RoleDetail = RoleSummary & {
  permission_keys: string[];
};


---

# src/gps_density/roles/service.py L12-91
class RoleService:
    def __init__(
        self,
        repository: RoleRepository,
        *,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._now = now or (lambda: datetime.now(timezone.utc))

    def list_roles(self) -> tuple[RoleSummary, ...]:
        return self._repository.list_roles()

    def get_role(self, role_id: UUID) -> RoleDetail | None:
        return self._repository.get_role(role_id)

    def list_permissions(self) -> tuple[PermissionView, ...]:
        return self._repository.list_permissions()

    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        return self._repository.list_audit_events(
            actor_user_id=actor_user_id,
            action=action,
            from_at=from_at,
            to_at=to_at,
            page=page,
            page_size=page_size,
        )

    def create_role(
        self,
        *,
        actor_id: UUID,
        name: str,
        description: str,
        permission_keys: tuple[str, ...],
    ) -> RoleDetail:
        clean_name, normalized_name, clean_description = self._validated_text(
            name, description
        )
        keys = self._unique_permission_keys(permission_keys)
        return self._repository.create_role(
            actor_id=actor_id,
            name=clean_name,
            normalized_name=normalized_name,
            description=clean_description,
            permission_keys=keys,
            now=self._now(),
        )

    def update_role(
        self,
        *,
        actor_id: UUID,
        role_id: UUID,
        name: str,
        description: str,
        permission_keys: tuple[str, ...],
        expected_version: int,
    ) -> RoleDetail:
        if expected_version < 1:
            raise RoleValidationError("ROLE_VERSION_INVALID")
        clean_name, normalized_name, clean_description = self._validated_text(
            name, description
        )
        keys = self._unique_permission_keys(permission_keys)
        return self._repository.update_role(
            actor_id=actor_id,
            role_id=role_id,
            name=clean_name,
            normalized_name=normalized_name,

---

# src/gps_density/roles/service.py L71-96
    def update_role(
        self,
        *,
        actor_id: UUID,
        role_id: UUID,
        name: str,
        description: str,
        permission_keys: tuple[str, ...],
        expected_version: int,
    ) -> RoleDetail:
        if expected_version < 1:
            raise RoleValidationError("ROLE_VERSION_INVALID")
        clean_name, normalized_name, clean_description = self._validated_text(
            name, description
        )
        keys = self._unique_permission_keys(permission_keys)
        return self._repository.update_role(
            actor_id=actor_id,
            role_id=role_id,
            name=clean_name,
            normalized_name=normalized_name,
            description=clean_description,
            permission_keys=keys,
            expected_version=expected_version,
            now=self._now(),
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

# src/gps_density/roles/repository.py L226-289
    def update_role(
        self,
        *,
        actor_id: UUID,
        role_id: UUID,
        name: str,
        normalized_name: str,
        description: str,
        permission_keys: tuple[str, ...],
        expected_version: int,
        now: datetime,
    ) -> RoleDetail:
        try:
            with self._session_factory.begin() as session:
                role = session.get(Role, role_id)
                if role is None:
                    raise RoleValidationError("ROLE_NOT_FOUND")
                if role.is_system:
                    raise RoleConflict("ROLE_SYSTEM_IMMUTABLE")
                self._require_permissions(session, permission_keys)
                result = session.execute(
                    update(Role)
                    .where(
                        Role.id == role_id,
                        Role.version == expected_version,
                        Role.is_system.is_(False),
                    )
                    .values(
                        name=name,
                        normalized_name=normalized_name,
                        description=description,
                        version=Role.version + 1,
                        updated_at=now,
                    )
                )
                if result.rowcount != 1:
                    raise RoleConflict("ROLE_VERSION_CONFLICT")
                self._replace_permissions(
                    session,
                    role_id,
                    permission_keys,
                    actor_id=actor_id,
                    now=now,
                )
                self._add_audit(
                    session,
                    actor_id=actor_id,
                    action="role.update",
                    role_id=role_id,
                    changes={
                        "name": name,
                        "permission_keys": list(permission_keys),
                        "version": expected_version + 1,
                    },
                    now=now,
                )
                session.flush()
                updated_role = session.get(Role, role_id)
                if updated_role is None:
                    raise RoleValidationError("ROLE_NOT_FOUND")
                session.refresh(updated_role)
                return self._role_detail(session, updated_role)
        except IntegrityError as error:
            self._raise_integrity(error)

---

# src/gps_density/roles/repository.py L77-156
class RoleRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_permissions(self) -> tuple[PermissionView, ...]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(Permission).order_by(Permission.sort_order, Permission.key)
            ).all()
            return tuple(self._permission_view(row) for row in rows)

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

    def get_role(self, role_id: UUID) -> RoleDetail | None:
        with self._session_factory() as session:
            role = session.get(Role, role_id)
            if role is None:
                return None
            return self._role_detail(session, role)

    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        if page < 1 or not 1 <= page_size <= 100:
            raise RoleValidationError("AUDIT_PAGINATION_INVALID")
        conditions = []
        if actor_user_id is not None:
            conditions.append(
                SecurityAuditEvent.actor_user_id == actor_user_id
            )
        if action:
            conditions.append(SecurityAuditEvent.action == action.strip())
        if from_at is not None:
            conditions.append(SecurityAuditEvent.created_at >= from_at)
        if to_at is not None:
            conditions.append(SecurityAuditEvent.created_at <= to_at)
        with self._session_factory() as session:
            total = session.scalar(
                select(func.count())
                .select_from(SecurityAuditEvent)
                .where(*conditions)
            )
            rows = session.scalars(
                select(SecurityAuditEvent)
                .where(*conditions)
                .order_by(
                    SecurityAuditEvent.created_at.desc(),
                    SecurityAuditEvent.id.desc(),

---

# src/gps_density/roles/router.py L195-199
def _detail_response(role: RoleDetail) -> RoleDetailResponse:
    return RoleDetailResponse(
        **_summary_response(role).model_dump(),
        permission_keys=tuple(item.key for item in role.permissions),
    )

---

# src/gps_density/roles/schemas.py L22-31
class RoleSummaryResponse(BaseModel):
    id: UUID
    name: str
    description: str
    is_system: bool
    version: int
    user_count: int
    permission_count: int
    created_at: datetime
    updated_at: datetime

---

# src/gps_density/roles/repository.py L32-33
class RoleValidationError(RoleDomainError):
    """Raised when role input references invalid data."""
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


## s_15484c935ecf182d — L04

**Câu hỏi:** Where is the exponential backoff delay for retrying failed outbound emails computed?

**Ý gold (1):**

1. mail/service.py email_backoff_seconds: min(3600, 30*2^(attempt-1)) seconds with +/-20% random jitter.

**Ngữ cảnh:**

````text
# src/gps_density/mail/service.py L216-218
def email_backoff_seconds(attempt_count: int) -> float:
    base = min(3_600.0, 30.0 * (2 ** max(0, attempt_count - 1)))
    return base * random.uniform(0.8, 1.2)

---

# src/gps_density/mail/service.py L151-169
    def _retry_or_fail(
        self,
        claim: EmailOutboxRecord,
        error_code: str,
    ) -> EmailOutboxStatus:
        if claim.attempt_count >= self._max_attempts:
            self._mark_failed(claim, error_code)
            return EmailOutboxStatus.FAILED
        now = self._now()
        self._repository.mark_retry(
            claim.id,
            worker_id=self._worker_id,
            now=now,
            next_attempt_at=now
            + timedelta(seconds=self._backoff_seconds(claim.attempt_count)),
            error_code=error_code,
            error_message=_safe_error_message(error_code),
        )
        return EmailOutboxStatus.RETRY

---

# src/gps_density/mail/repository.py L107-129
    def mark_retry(
        self,
        outbox_id: UUID,
        *,
        worker_id: str,
        now: datetime,
        next_attempt_at: datetime,
        error_code: str,
        error_message: str,
    ) -> bool:
        return self._mark(
            outbox_id,
            worker_id=worker_id,
            values={
                "status": EmailOutboxStatus.RETRY,
                "next_attempt_at": next_attempt_at,
                "lease_owner": None,
                "lease_expires_at": None,
                "last_error_code": error_code,
                "last_error_message": error_message,
                "updated_at": now,
            },
        )

---

# src/gps_density/mail/types.py L6-11
class EmailOutboxStatus(StrEnum):
    PENDING = "pending"
    SENDING = "sending"
    RETRY = "retry"
    SENT = "sent"
    FAILED = "failed"

---

# src/gps_density/mail/provider.py L31-37
class RetryableMailError(MailDeliveryError):
    def __init__(
        self,
        code: str = "SMTP_TEMPORARY",
        message: str = "SMTP tạm thời không khả dụng.",
    ) -> None:
        super().__init__(code, message)

---

# src/gps_density/mail/service.py L50-129
class EmailOutboxWorker:
    def __init__(
        self,
        repository: EmailOutboxRepository,
        provider: MailProvider,
        codec: OutboxPayloadCodec,
        *,
        worker_id: str,
        public_origin: str,
        lease_seconds: int,
        max_attempts: int,
        idle_seconds: float = 5.0,
        now: Callable[[], datetime],
        backoff_seconds: Callable[[int], float] | None = None,
        stop_event: Event | None = None,
        engine: Any | None = None,
    ) -> None:
        if lease_seconds <= 0:
            raise ValueError("lease_seconds must be greater than zero")
        if max_attempts <= 0:
            raise ValueError("max_attempts must be greater than zero")
        if idle_seconds < 0:
            raise ValueError("idle_seconds must be zero or greater")
        self._repository = repository
        self._provider = provider
        self._codec = codec
        self._worker_id = worker_id
        self._public_origin = public_origin.rstrip("/")
        self._lease_seconds = lease_seconds
        self._max_attempts = max_attempts
        self._idle_seconds = idle_seconds
        self._now = now
        self._backoff_seconds = backoff_seconds or email_backoff_seconds
        self._stop_event = stop_event or Event()
        self._engine = engine
        self._closed = False

    def run_once(self) -> EmailWorkerResult:
        claim = self._repository.claim_next(
            worker_id=self._worker_id,
            now=self._now(),
            lease_seconds=self._lease_seconds,
        )
        if claim is None:
            return EmailWorkerResult(False, None, None)

        try:
            message = self._build_message(claim)
        except OutboxMessageError as error:
            self._repository.mark_failed(
                claim.id,
                worker_id=self._worker_id,
                now=self._now(),
                error_code=error.code,
                error_message=_safe_error_message(error.code),
            )
            return EmailWorkerResult(
                True,
                claim.id,
                EmailOutboxStatus.FAILED,
            )

        try:
            self._provider.send(message)
        except PermanentMailError as error:
            self._mark_failed(claim, error.code)
            status = EmailOutboxStatus.FAILED
        except RetryableMailError as error:
            status = self._retry_or_fail(claim, error.code)
        except Exception:
            status = self._retry_or_fail(claim, "MAIL_PROVIDER_UNEXPECTED")
        else:
            self._repository.mark_sent(
                claim.id,
                worker_id=self._worker_id,
                now=self._now(),
            )
            status = EmailOutboxStatus.SENT
        return EmailWorkerResult(True, claim.id, status)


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

---

# src/gps_density/mail/repository.py L15-30
class EmailOutboxRecord:
    id: UUID
    user_id: UUID
    recipient: str
    template: str
    encrypted_payload: bytes | None
    status: EmailOutboxStatus
    attempt_count: int
    next_attempt_at: datetime | None
    lease_owner: str | None
    lease_expires_at: datetime | None
    last_error_code: str | None
    last_error_message: str | None
    sent_at: datetime | None
    created_at: datetime
    updated_at: datetime

---

# src/gps_density/mail/repository.py L33-112
class EmailOutboxRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get(self, outbox_id: UUID) -> EmailOutboxRecord | None:
        with self._session_factory() as session:
            row = session.get(EmailOutbox, outbox_id)
            return None if row is None else self._record(row)

    def claim_next(
        self,
        *,
        worker_id: str,
        now: datetime,
        lease_seconds: int,
    ) -> EmailOutboxRecord | None:
        if lease_seconds <= 0:
            raise ValueError("lease_seconds must be greater than zero")
        due = and_(
            EmailOutbox.status.in_(
                (EmailOutboxStatus.PENDING, EmailOutboxStatus.RETRY)
            ),
            or_(
                EmailOutbox.next_attempt_at.is_(None),
                EmailOutbox.next_attempt_at <= now,
            ),
        )
        expired_lease = and_(
            EmailOutbox.status == EmailOutboxStatus.SENDING,
            EmailOutbox.lease_expires_at.is_not(None),
            EmailOutbox.lease_expires_at <= now,
        )
        with self._session_factory.begin() as session:
            row = session.scalar(
                select(EmailOutbox)
                .where(or_(due, expired_lease))
                .order_by(EmailOutbox.created_at, EmailOutbox.id)
                .with_for_update(skip_locked=True)
                .limit(1)
            )
            if row is None:
                return None
            row.status = EmailOutboxStatus.SENDING
            row.attempt_count += 1
            row.next_attempt_at = None
            row.lease_owner = worker_id
            row.lease_expires_at = now + timedelta(seconds=lease_seconds)
            row.updated_at = now
            session.flush()
            return self._record(row)

    def mark_sent(
        self,
        outbox_id: UUID,
        *,
        worker_id: str,
        now: datetime,
    ) -> bool:
        return self._mark(
            outbox_id,
            worker_id=worker_id,
            values={
                "status": EmailOutboxStatus.SENT,
                "encrypted_payload": None,
                "next_attempt_at": None,
                "lease_owner": None,
                "lease_expires_at": None,
                "last_error_code": None,
                "last_error_message": None,
                "sent_at": now,
                "updated_at": now,
            },
        )

    def mark_retry(
        self,
        outbox_id: UUID,
        *,
        worker_id: str,
        now: datetime,

---

# src/gps_density/mail/provider.py L112-119
def _raise_smtp_response(code: int) -> None:
    if 400 <= code < 500:
        raise RetryableMailError(
            "SMTP_TEMPORARY", "SMTP tạm thời không khả dụng."
        ) from None
    raise PermanentMailError(
        "SMTP_REJECTED", "SMTP từ chối gửi email."
    ) from None

---

# src/gps_density/accounts/models.py L67-112
class EmailOutbox(Base):
    __tablename__ = "email_outbox"
    __table_args__ = (
        CheckConstraint(
            "attempt_count >= 0", name="ck_email_outbox_attempt_count"
        ),
        Index(
            "ix_email_outbox_claim",
            "status",
            "next_attempt_at",
            "lease_expires_at",
            "created_at",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    recipient: Mapped[str] = mapped_column(String(320), nullable=False)
    template: Mapped[str] = mapped_column(String(100), nullable=False)
    encrypted_payload: Mapped[bytes | None] = mapped_column(LargeBinary)
    status: Mapped[EmailOutboxStatus] = mapped_column(
        EMAIL_OUTBOX_STATUS_TYPE,
        nullable=False,
        default=EmailOutboxStatus.PENDING,
    )
    attempt_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    lease_owner: Mapped[str | None] = mapped_column(String(200))
    lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error_code: Mapped[str | None] = mapped_column(String(100))
    last_error_message: Mapped[str | None] = mapped_column(Text)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

---

# src/gps_density/mail/service.py L38-41
class EmailWorkerResult:
    claimed: bool
    outbox_id: UUID | None
    status: EmailOutboxStatus | None

---

# src/gps_density/mail/service.py L221-225
def _safe_error_message(error_code: str) -> str:
    return SAFE_ERROR_MESSAGES.get(
        error_code,
        "Không thể gửi email do lỗi không xác định.",
    )

---

# src/gps_density/mail/provider.py L25-28
class MailDeliveryError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(message)

---

# src/gps_density/mail/repository.py L155-172
    def _mark(
        self,
        outbox_id: UUID,
        *,
        worker_id: str,
        values: dict[str, object],
    ) -> bool:
        with self._session_factory.begin() as session:
            result = session.execute(
                update(EmailOutbox)
                .where(
                    EmailOutbox.id == outbox_id,
                    EmailOutbox.status == EmailOutboxStatus.SENDING,
                    EmailOutbox.lease_owner == worker_id,
                )
                .values(**values)
            )
            return result.rowcount == 1

---

# src/gps_density/accounts/models.py L24-25
def _enum_values(enum_class: type[EmailOutboxStatus]) -> list[str]:
    return [member.value for member in enum_class]
````


## s_3e7602b0b8878ed8 — H01

**Câu hỏi:** What happens when a refresh token that has already been rotated is presented again?

**Ý gold (2):**

1. Reuse detection: rotate_refresh sees a non-ACTIVE token, revokes the whole session family (_revoke_family), writes an auth.refresh.reuse audit event and returns 'reused'
2. AuthService.refresh raises AUTH_REFRESH_REUSED (401).

**Ngữ cảnh:**

````text
# src/gps_density/auth/repository.py L187-266
    def rotate_refresh(
        self,
        old_token_hash: str,
        *,
        new_access_token_hash: str,
        new_refresh_token_hash: str,
        now: datetime,
        access_ttl_seconds: int,
        refresh_idle_ttl_seconds: int,
    ) -> RotationResult:
        result = RotationResult("invalid")
        with self._session_factory.begin() as session:
            old_token = session.scalar(
                select(AuthRefreshToken)
                .where(AuthRefreshToken.token_hash == old_token_hash)
                .with_for_update()
            )
            if old_token is None:
                return result

            auth_session = session.scalar(
                select(AuthSession)
                .where(AuthSession.id == old_token.session_id)
                .with_for_update()
            )
            if auth_session is None:
                return result

            if old_token.status is not RefreshTokenStatus.ACTIVE:
                self._revoke_family(session, auth_session, now=now)
                session.add(
                    SecurityAuditEvent(
                        actor_user_id=auth_session.user_id,
                        action="auth.refresh.reuse",
                        target_type="auth_session",
                        target_id=str(auth_session.id),
                        result="blocked",
                        request_id=None,
                        ip_address=auth_session.ip_address,
                        changes_json=sanitize_audit_changes(
                            {"reason": "refresh_token_reuse"}
                        ),
                        created_at=now,
                    )
                )
                result = RotationResult("reused")
            elif (
                old_token.expires_at <= now
                or auth_session.idle_expires_at <= now
                or auth_session.absolute_expires_at <= now
            ):
                self._revoke_family(session, auth_session, now=now)
                result = RotationResult("expired")
            elif auth_session.revoked_at is not None:
                self._revoke_family(session, auth_session, now=now)
                result = RotationResult("invalid")
            else:
                user = session.get(User, auth_session.user_id)
                if user is None or user.status is not UserStatus.ACTIVE:
                    self._revoke_family(session, auth_session, now=now)
                    result = RotationResult("invalid")
                else:
                    refresh_expires_at = min(
                        now + timedelta(seconds=refresh_idle_ttl_seconds),
                        auth_session.absolute_expires_at,
                    )
                    access_expires_at = min(
                        now + timedelta(seconds=access_ttl_seconds),
                        refresh_expires_at,
                    )
                    new_refresh_token = AuthRefreshToken(
                        id=uuid4(),
                        session_id=auth_session.id,
                        token_hash=new_refresh_token_hash,
                        status=RefreshTokenStatus.ACTIVE,
                        expires_at=refresh_expires_at,
                        consumed_at=None,
                        revoked_at=None,
                        replaced_by_id=None,
                        created_at=now,

---

# src/gps_density/auth/service.py L128-164
    def refresh(self, refresh_token: str) -> TokenPair:
        now = self._clock()
        new_access_token = generate_opaque_token()
        new_refresh_token = generate_opaque_token()
        result = self._repository.rotate_refresh(
            self._token_hash(refresh_token),
            new_access_token_hash=self._token_hash(new_access_token),
            new_refresh_token_hash=self._token_hash(new_refresh_token),
            now=now,
            access_ttl_seconds=self._settings.access_ttl_seconds,
            refresh_idle_ttl_seconds=self._settings.refresh_idle_ttl_seconds,
        )
        if result.status == "reused":
            raise AuthFailure(
                "AUTH_REFRESH_REUSED",
                "Refresh token đã được sử dụng lại; phiên đăng nhập đã bị thu hồi.",
                401,
            )
        if result.status == "expired":
            raise AuthFailure(
                "AUTH_REFRESH_EXPIRED",
                "Phiên đăng nhập đã hết hạn.",
                401,
            )
        if result.status != "rotated" or result.session is None:
            raise AuthFailure(
                "AUTH_REFRESH_INVALID",
                "Refresh token không hợp lệ.",
                401,
            )
        return TokenPair(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            access_expires_at=result.session.access_expires_at,
            refresh_expires_at=result.session.refresh_expires_at,
            principal=self._principal(result.session.identity),
        )

---

# src/gps_density/auth/repository.py L43-45
class RotationResult:
    status: Literal["rotated", "invalid", "expired", "reused"]
    session: SessionRecord | None = None

---

# src/gps_density/auth/router.py L51-67
    def refresh(
        request: Request,
        response: Response,
        refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE),
    ) -> AuthResponse:
        if not refresh_token:
            raise ApiError(401, "AUTH_REFRESH_INVALID", "Refresh token không hợp lệ.")
        pair = _run_auth_operation(
            lambda: _auth_service(request).refresh(refresh_token)
        )
        _set_auth_cookies(
            response,
            pair,
            settings,
            csrf_token=request.cookies.get(CSRF_COOKIE),
        )
        return _auth_response(pair)

---

# src/gps_density/auth/types.py L4-7
class RefreshTokenStatus(StrEnum):
    ACTIVE = "active"
    CONSUMED = "consumed"
    REVOKED = "revoked"

---

# src/gps_density/auth/models.py L77-105
class AuthRefreshToken(Base):
    __tablename__ = "auth_refresh_tokens"
    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_auth_refresh_tokens_token_hash"),
        CheckConstraint("expires_at > created_at", name="ck_refresh_token_expiry"),
        Index("ix_auth_refresh_tokens_lookup", "token_hash", "status"),
        Index("ix_auth_refresh_tokens_session", "session_id", "created_at"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid4
    )
    session_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("auth_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[RefreshTokenStatus] = mapped_column(
        REFRESH_TOKEN_STATUS_TYPE, nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    replaced_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("auth_refresh_tokens.id", ondelete="SET NULL"),
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

---

# src/gps_density/auth/service.py L36-41
class TokenPair:
    access_token: str
    refresh_token: str
    access_expires_at: datetime
    refresh_expires_at: datetime
    principal: Principal

---

# src/gps_density/auth/repository.py L367-389
    def _revoke_family(
        session: Session, auth_session: AuthSession, *, now: datetime
    ) -> None:
        family_session_ids = list(
            session.scalars(
                select(AuthSession.id).where(
                    AuthSession.family_id == auth_session.family_id
                )
            ).all()
        )
        session.execute(
            update(AuthSession)
            .where(AuthSession.id.in_(family_session_ids))
            .values(revoked_at=now)
        )
        session.execute(
            update(AuthRefreshToken)
            .where(
                AuthRefreshToken.session_id.in_(family_session_ids),
                AuthRefreshToken.status == RefreshTokenStatus.ACTIVE,
            )
            .values(status=RefreshTokenStatus.REVOKED, revoked_at=now)
        )

---

# src/gps_density/auth/repository.py L36-39
class SessionRecord:
    identity: IdentityRecord
    access_expires_at: datetime
    refresh_expires_at: datetime

---

# src/gps_density/auth/service.py L52-131
class AuthService:
    def __init__(
        self,
        repository: AuthRepository,
        settings: AuthSettings,
        *,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._settings = settings
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def login(
        self,
        email: str,
        password: str,
        *,
        client: ClientContext,
    ) -> TokenPair:
        now = self._clock()
        try:
            normalized_email = normalize_email(email)
        except ValueError:
            self._raise_invalid_credentials()

        user = self._repository.find_user_for_login(normalized_email)
        password_matches = user is not None and verify_password(
            password, user.password_hash
        )
        account_can_login = (
            user is not None
            and user.status is UserStatus.ACTIVE
            and (user.locked_until is None or user.locked_until <= now)
        )
        if not password_matches or not account_can_login:
            if (
                user is not None
                and user.status is UserStatus.ACTIVE
                and not password_matches
                and (user.locked_until is None or user.locked_until <= now)
            ):
                self._repository.record_login_failure(
                    user.id,
                    now=now,
                    window_seconds=self._settings.login_window_seconds,
                    max_failures=self._settings.login_max_failures,
                    lock_seconds=self._settings.login_lock_seconds,
                )
            self._raise_invalid_credentials()

        assert user is not None
        access_token = generate_opaque_token()
        refresh_token = generate_opaque_token()
        session = self._repository.create_session(
            user.id,
            access_token_hash=self._token_hash(access_token),
            refresh_token_hash=self._token_hash(refresh_token),
            now=now,
            access_ttl_seconds=self._settings.access_ttl_seconds,
            refresh_idle_ttl_seconds=self._settings.refresh_idle_ttl_seconds,
            session_absolute_ttl_seconds=(
                self._settings.session_absolute_ttl_seconds
            ),
            ip_address=client.ip_address,
            user_agent=client.user_agent,
        )
        if session is None:
            self._raise_invalid_credentials()
        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            access_expires_at=session.access_expires_at,
            refresh_expires_at=session.refresh_expires_at,
            principal=self._principal(session.identity),
        )

    def refresh(self, refresh_token: str) -> TokenPair:
        now = self._clock()
        new_access_token = generate_opaque_token()
        new_refresh_token = generate_opaque_token()

---

# src/gps_density/auth/service.py L181-182
    def _token_hash(self, raw_token: str) -> str:
        return hash_token(raw_token, self._settings.token_pepper)

---

# src/gps_density/core/security.py L58-59
def generate_opaque_token() -> str:
    return secrets.token_urlsafe(32)
````


## s_b3b7487c2bc96927 — L04

**Câu hỏi:** Where is the exponential backoff delay for retrying failed outbound emails computed?

**Ý gold (1):**

1. mail/service.py email_backoff_seconds: min(3600, 30*2^(attempt-1)) seconds with +/-20% random jitter.

**Ngữ cảnh:**

````text
# src/gps_density/mail/service.py L216-218
def email_backoff_seconds(attempt_count: int) -> float:
    base = min(3_600.0, 30.0 * (2 ** max(0, attempt_count - 1)))
    return base * random.uniform(0.8, 1.2)

---

# src/gps_density/mail/service.py L151-169
    def _retry_or_fail(
        self,
        claim: EmailOutboxRecord,
        error_code: str,
    ) -> EmailOutboxStatus:
        if claim.attempt_count >= self._max_attempts:
            self._mark_failed(claim, error_code)
            return EmailOutboxStatus.FAILED
        now = self._now()
        self._repository.mark_retry(
            claim.id,
            worker_id=self._worker_id,
            now=now,
            next_attempt_at=now
            + timedelta(seconds=self._backoff_seconds(claim.attempt_count)),
            error_code=error_code,
            error_message=_safe_error_message(error_code),
        )
        return EmailOutboxStatus.RETRY

---

# src/gps_density/mail/repository.py L107-129
    def mark_retry(
        self,
        outbox_id: UUID,
        *,
        worker_id: str,
        now: datetime,
        next_attempt_at: datetime,
        error_code: str,
        error_message: str,
    ) -> bool:
        return self._mark(
            outbox_id,
            worker_id=worker_id,
            values={
                "status": EmailOutboxStatus.RETRY,
                "next_attempt_at": next_attempt_at,
                "lease_owner": None,
                "lease_expires_at": None,
                "last_error_code": error_code,
                "last_error_message": error_message,
                "updated_at": now,
            },
        )

---

# src/gps_density/mail/types.py L6-11
class EmailOutboxStatus(StrEnum):
    PENDING = "pending"
    SENDING = "sending"
    RETRY = "retry"
    SENT = "sent"
    FAILED = "failed"

---

# src/gps_density/mail/provider.py L31-37
class RetryableMailError(MailDeliveryError):
    def __init__(
        self,
        code: str = "SMTP_TEMPORARY",
        message: str = "SMTP tạm thời không khả dụng.",
    ) -> None:
        super().__init__(code, message)

---

# src/gps_density/mail/service.py L50-129
class EmailOutboxWorker:
    def __init__(
        self,
        repository: EmailOutboxRepository,
        provider: MailProvider,
        codec: OutboxPayloadCodec,
        *,
        worker_id: str,
        public_origin: str,
        lease_seconds: int,
        max_attempts: int,
        idle_seconds: float = 5.0,
        now: Callable[[], datetime],
        backoff_seconds: Callable[[int], float] | None = None,
        stop_event: Event | None = None,
        engine: Any | None = None,
    ) -> None:
        if lease_seconds <= 0:
            raise ValueError("lease_seconds must be greater than zero")
        if max_attempts <= 0:
            raise ValueError("max_attempts must be greater than zero")
        if idle_seconds < 0:
            raise ValueError("idle_seconds must be zero or greater")
        self._repository = repository
        self._provider = provider
        self._codec = codec
        self._worker_id = worker_id
        self._public_origin = public_origin.rstrip("/")
        self._lease_seconds = lease_seconds
        self._max_attempts = max_attempts
        self._idle_seconds = idle_seconds
        self._now = now
        self._backoff_seconds = backoff_seconds or email_backoff_seconds
        self._stop_event = stop_event or Event()
        self._engine = engine
        self._closed = False

    def run_once(self) -> EmailWorkerResult:
        claim = self._repository.claim_next(
            worker_id=self._worker_id,
            now=self._now(),
            lease_seconds=self._lease_seconds,
        )
        if claim is None:
            return EmailWorkerResult(False, None, None)

        try:
            message = self._build_message(claim)
        except OutboxMessageError as error:
            self._repository.mark_failed(
                claim.id,
                worker_id=self._worker_id,
                now=self._now(),
                error_code=error.code,
                error_message=_safe_error_message(error.code),
            )
            return EmailWorkerResult(
                True,
                claim.id,
                EmailOutboxStatus.FAILED,
            )

        try:
            self._provider.send(message)
        except PermanentMailError as error:
            self._mark_failed(claim, error.code)
            status = EmailOutboxStatus.FAILED
        except RetryableMailError as error:
            status = self._retry_or_fail(claim, error.code)
        except Exception:
            status = self._retry_or_fail(claim, "MAIL_PROVIDER_UNEXPECTED")
        else:
            self._repository.mark_sent(
                claim.id,
                worker_id=self._worker_id,
                now=self._now(),
            )
            status = EmailOutboxStatus.SENT
        return EmailWorkerResult(True, claim.id, status)


---

# src/gps_density/mail/repository.py L131-153
    def mark_failed(
        self,
        outbox_id: UUID,
        *,
        worker_id: str,
        now: datetime,
        error_code: str,
        error_message: str,
    ) -> bool:
        return self._mark(
            outbox_id,
            worker_id=worker_id,
            values={
                "status": EmailOutboxStatus.FAILED,
                "encrypted_payload": None,
                "next_attempt_at": None,
                "lease_owner": None,
                "lease_expires_at": None,
                "last_error_code": error_code,
                "last_error_message": error_message,
                "updated_at": now,
            },
        )

---

# src/gps_density/map_api/builder.py L43-43
    def requeue_failed(self, from_date: date, to_date: date) -> int: ...

---

# src/gps_density/cli.py L662-664
def _live_retry_delay(attempt_number: int) -> float:
    base = min(300.0, 5.0 * (2 ** max(0, attempt_number - 1)))
    return base * random.uniform(0.8, 1.2)

---

# src/gps_density/operations/backfill_worker.py L251-267
    def _apply_rate_limit_cooldown(
        self,
        error: RetryableEupfinError,
    ) -> None:
        if error.status_code != 429:
            return
        now = self._now()
        delay = (
            60.0
            if error.retry_after_seconds is None
            else max(0.0, error.retry_after_seconds)
        )
        self._repository.apply_provider_cooldown(
            now + timedelta(seconds=delay),
            str(error),
            now,
        )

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

---

# src/gps_density/mail/provider.py L112-119
def _raise_smtp_response(code: int) -> None:
    if 400 <= code < 500:
        raise RetryableMailError(
            "SMTP_TEMPORARY", "SMTP tạm thời không khả dụng."
        ) from None
    raise PermanentMailError(
        "SMTP_REJECTED", "SMTP từ chối gửi email."
    ) from None

---

# src/gps_density/mail/repository.py L33-112
class EmailOutboxRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get(self, outbox_id: UUID) -> EmailOutboxRecord | None:
        with self._session_factory() as session:
            row = session.get(EmailOutbox, outbox_id)
            return None if row is None else self._record(row)

    def claim_next(
        self,
        *,
        worker_id: str,
        now: datetime,
        lease_seconds: int,
    ) -> EmailOutboxRecord | None:
        if lease_seconds <= 0:
            raise ValueError("lease_seconds must be greater than zero")
        due = and_(
            EmailOutbox.status.in_(
                (EmailOutboxStatus.PENDING, EmailOutboxStatus.RETRY)
            ),
            or_(
                EmailOutbox.next_attempt_at.is_(None),
                EmailOutbox.next_attempt_at <= now,
            ),
        )
        expired_lease = and_(
            EmailOutbox.status == EmailOutboxStatus.SENDING,
            EmailOutbox.lease_expires_at.is_not(None),
            EmailOutbox.lease_expires_at <= now,
        )
        with self._session_factory.begin() as session:
            row = session.scalar(
                select(EmailOutbox)
                .where(or_(due, expired_lease))
                .order_by(EmailOutbox.created_at, EmailOutbox.id)
                .with_for_update(skip_locked=True)
                .limit(1)
            )
            if row is None:
                return None
            row.status = EmailOutboxStatus.SENDING
            row.attempt_count += 1
            row.next_attempt_at = None
            row.lease_owner = worker_id
            row.lease_expires_at = now + timedelta(seconds=lease_seconds)
            row.updated_at = now
            session.flush()
            return self._record(row)

    def mark_sent(
        self,
        outbox_id: UUID,
        *,
        worker_id: str,
        now: datetime,
    ) -> bool:
        return self._mark(
            outbox_id,
            worker_id=worker_id,
            values={
                "status": EmailOutboxStatus.SENT,
                "encrypted_payload": None,
                "next_attempt_at": None,
                "lease_owner": None,
                "lease_expires_at": None,
                "last_error_code": None,
                "last_error_message": None,
                "sent_at": now,
                "updated_at": now,
            },
        )

    def mark_retry(
        self,
        outbox_id: UUID,
        *,
        worker_id: str,
        now: datetime,

---

# src/gps_density/operations/backfill_worker.py L235-249
    def _schedule_retry(
        self,
        job_id: int,
        attempt_number: int,
        error: str,
    ) -> None:
        now = self._now()
        delay = max(0.0, self._backoff_seconds(attempt_number))
        self._repository.retry_reconciliation_job(
            job_id,
            self._instance_id,
            error,
            now=now,
            next_retry_at=now + timedelta(seconds=delay),
        )

---

# src/gps_density/mail/config.py L16-20
class AccountMailSettings:
    encryption_key: str = field(repr=False)
    activation_ttl_hours: int = 48
    outbox_lease_seconds: int = 120
    outbox_max_attempts: int = 8

---

# src/gps_density/mail/repository.py L15-30
class EmailOutboxRecord:
    id: UUID
    user_id: UUID
    recipient: str
    template: str
    encrypted_payload: bytes | None
    status: EmailOutboxStatus
    attempt_count: int
    next_attempt_at: datetime | None
    lease_owner: str | None
    lease_expires_at: datetime | None
    last_error_code: str | None
    last_error_message: str | None
    sent_at: datetime | None
    created_at: datetime
    updated_at: datetime

---

# src/gps_density/operations/scheduler.py L199-216
    def _apply_rate_limit_cooldown(
        self,
        error: RetryableEupfinError,
    ) -> datetime | None:
        if error.status_code != 429:
            return None
        now = self._now()
        delay = (
            60.0
            if error.retry_after_seconds is None
            else max(0.0, error.retry_after_seconds)
        )
        self._repository.apply_provider_cooldown(
            now + timedelta(seconds=delay),
            str(error),
            now,
        )
        return now

---

# src/gps_density/map_api/builder.py L39-39
    def recover_expired(self, now: datetime) -> int: ...

---

# src/gps_density/mail/service.py L44-47
class OutboxMessageError(RuntimeError):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)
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


## s_9ed6c5c4d528e166 — T01

**Câu hỏi:** Trace a login request from the HTTP endpoint down to password verification. Which functions are involved?

**Ý gold (4):**

1. create_auth_router.login
2. → _login_with_rate_limit (IP block check, record failure/success)
3. → AuthService.login
4. → verify_password (argon2) and repository.record_login_failure on a wrong password.

**Ngữ cảnh:**

````text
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

# web/src/features/auth/auth-api.ts L11-20
export async function login(email: string, password: string) {
  clearCsrfToken();
  const response = await apiRequest<AuthResponse>(`${AUTH_ROOT}/login`, {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  await ensureCsrfToken();
  return response;
}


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

# src/gps_density/auth/schemas.py L9-11
class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=128)

---

# src/gps_density/auth/router.py L41-48
    def login(
        payload: LoginRequest,
        request: Request,
        response: Response,
    ) -> AuthResponse:
        pair = _login_with_rate_limit(request, payload)
        _set_auth_cookies(response, pair, settings)
        return _auth_response(pair)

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

# src/gps_density/auth/router.py L206-210
def _auth_response(pair: TokenPair) -> AuthResponse:
    return AuthResponse(
        user=_user_response(pair.principal),
        access_expires_at=pair.access_expires_at,
    )

---

# src/gps_density/auth/router.py L223-224
def _auth_service(request: Request) -> AuthService:
    return request.app.state.auth_service

---

# web/src/lib/api-client.ts L156-172
export function ensureCsrfToken(): Promise<string> {
  if (csrfToken) {
    return Promise.resolve(csrfToken);
  }
  if (!csrfInFlight) {
    csrfInFlight = fetchCsrfToken()
      .then((token) => {
        csrfToken = token;
        return token;
      })
      .finally(() => {
        csrfInFlight = null;
      });
  }
  return csrfInFlight;
}


---

# src/gps_density/auth/router.py L227-233
def _client_context(request: Request) -> ClientContext:
    ip_address = request.client.host[:45] if request.client else None
    user_agent = request.headers.get("User-Agent")
    return ClientContext(
        ip_address=ip_address,
        user_agent=user_agent[:512] if user_agent else None,
    )

---

# src/gps_density/auth/service.py L36-41
class TokenPair:
    access_token: str
    refresh_token: str
    access_expires_at: datetime
    refresh_expires_at: datetime
    principal: Principal

---

# src/gps_density/auth/service.py L44-49
class AuthFailure(RuntimeError):
    def __init__(self, code: str, message: str, status_code: int) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code

---

# src/gps_density/auth/router.py L34-113
def create_auth_router(
    settings: AuthSettings,
    account_service: AccountService | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])

    @router.post("/login", response_model=AuthResponse)
    def login(
        payload: LoginRequest,
        request: Request,
        response: Response,
    ) -> AuthResponse:
        pair = _login_with_rate_limit(request, payload)
        _set_auth_cookies(response, pair, settings)
        return _auth_response(pair)

    @router.post("/refresh", response_model=AuthResponse)
    def refresh(
        request: Request,
        response: Response,
        refresh_token: str | None = Cookie(default=None, alias=REFRESH_COOKIE),
    ) -> AuthResponse:
        if not refresh_token:
            raise ApiError(401, "AUTH_REFRESH_INVALID", "Refresh token không hợp lệ.")
        pair = _run_auth_operation(
            lambda: _auth_service(request).refresh(refresh_token)
        )
        _set_auth_cookies(
            response,
            pair,
            settings,
            csrf_token=request.cookies.get(CSRF_COOKIE),
        )
        return _auth_response(pair)

    @router.post("/logout", status_code=204)
    def logout(
        request: Request,
        response: Response,
        access_token: str | None = Cookie(default=None, alias=ACCESS_COOKIE),
    ) -> None:
        if access_token:
            _auth_service(request).logout(access_token)
        _delete_auth_cookies(response, settings)

    @router.get("/csrf", response_model=CsrfTokenResponse)
    def csrf_token(
        response: Response,
        token: str | None = Cookie(default=None, alias=CSRF_COOKIE),
    ) -> CsrfTokenResponse:
        if not token:
            token = generate_opaque_token()
            _set_csrf_cookie(response, token, settings)
        response.headers["Cache-Control"] = "no-store"
        return CsrfTokenResponse(csrf_token=token)

    @router.get("/me", response_model=CurrentUserResponse)
    def me(
        request: Request,
        access_token: str | None = Cookie(default=None, alias=ACCESS_COOKIE),
    ) -> CurrentUserResponse:
        if not access_token:
            raise ApiError(401, "AUTH_REQUIRED", "Vui lòng đăng nhập.")
        principal = _run_auth_operation(
            lambda: _auth_service(request).authenticate_access(access_token)
        )
        return CurrentUserResponse(user=_user_response(principal))

    if account_service is not None:

        @router.post("/activate", status_code=204)
        def activate_account(
            payload: ActivateAccountRequest,
            request: Request,
        ) -> Response:
            limiter = request.app.state.login_rate_limiter
            client_ip = request.client.host if request.client else None
            if not limiter.consume(
                "activation",
                client_ip,

---

# src/gps_density/auth/router.py L132-163
def _set_auth_cookies(
    response: Response,
    pair: TokenPair,
    settings: AuthSettings,
    *,
    csrf_token: str | None = None,
) -> None:
    common = {
        "secure": settings.cookie_secure,
        "samesite": "lax",
    }
    response.set_cookie(
        ACCESS_COOKIE,
        pair.access_token,
        max_age=settings.access_ttl_seconds,
        path="/api",
        httponly=True,
        **common,
    )
    response.set_cookie(
        REFRESH_COOKIE,
        pair.refresh_token,
        max_age=settings.refresh_idle_ttl_seconds,
        path="/api/v1/auth",
        httponly=True,
        **common,
    )
    _set_csrf_cookie(
        response,
        csrf_token or generate_opaque_token(),
        settings,
    )

---

# web/src/lib/api-client.ts L173-176
export function clearCsrfToken(): void {
  csrfToken = null;
}


---

# src/gps_density/api/dependencies.py L12-21
def current_principal(
    request: Request,
    access_token: Annotated[str | None, Cookie(alias="haft_access")] = None,
) -> Principal:
    if not access_token:
        raise ApiError(401, "AUTH_REQUIRED", "Vui lòng đăng nhập.")
    try:
        return request.app.state.auth_service.authenticate_access(access_token)
    except AuthFailure:
        raise ApiError(401, "AUTH_REQUIRED", "Vui lòng đăng nhập.") from None

---

# web/src/lib/api-client.ts L177-213
async function fetchCsrfToken(): Promise<string> {
  let response: Response;
  try {
    response = await fetch(buildApiUrl(CSRF_PATH), {
      method: "GET",
      headers: { Accept: "application/json" },
      credentials: "include",
    });
  } catch {
    throw new ApiClientError(
      0,
      "NETWORK_ERROR",
      "Không thể kết nối tới máy chủ.",
    );
  }
  if (!response.ok) {
    throw await toApiError(response);
  }
  if (!isJsonResponse(response)) {
    throw new ApiClientError(
      response.status,
      "API_RESPONSE_INVALID",
      "Máy chủ trả dữ liệu không hợp lệ.",
    );
  }

  const payload = (await response.json()) as CsrfTokenPayload;
  if (typeof payload.csrf_token !== "string" || !payload.csrf_token) {
    throw new ApiClientError(
      response.status,
      "API_RESPONSE_INVALID",
      "Máy chủ trả dữ liệu không hợp lệ.",
    );
  }
  return payload.csrf_token;
}


---

# src/gps_density/auth/service.py L196-201
    def _raise_invalid_credentials() -> None:
        raise AuthFailure(
            "AUTH_INVALID_CREDENTIALS",
            "Email hoặc mật khẩu không đúng.",
            401,
        )

---

# src/gps_density/auth/schemas.py L31-32
class CsrfTokenResponse(BaseModel):
    csrf_token: str

---

# web/src/features/auth/auth-api.ts L29-40
export async function logout() {
  try {
    await apiRequest<void>(`${AUTH_ROOT}/logout`, { method: "POST" });
  } catch (error) {
    if (error instanceof ApiClientError && error.status === 401) {
      clearCsrfToken();
    }
    throw error;
  }
  clearCsrfToken();
}


---

# src/gps_density/auth/router.py L105-127
        def activate_account(
            payload: ActivateAccountRequest,
            request: Request,
        ) -> Response:
            limiter = request.app.state.login_rate_limiter
            client_ip = request.client.host if request.client else None
            if not limiter.consume(
                "activation",
                client_ip,
                now=datetime.now(timezone.utc),
                limit=10,
                window_seconds=900,
            ):
                raise ApiError(
                    429,
                    "AUTH_RATE_LIMITED",
                    "Có quá nhiều yêu cầu. Vui lòng thử lại sau.",
                )
            try:
                account_service.activate(raw_token=payload.token)
            except AccountFailure as error:
                raise ApiError(400, error.code, error.message) from None
            return Response(status_code=204)

---

# src/gps_density/accounts/router.py L300-306
def _require_dynamic_permission(principal: Principal, permission_key: str) -> None:
    if permission_key not in principal.permission_keys:
        raise ApiError(
            403,
            "PERMISSION_DENIED",
            "Bạn không có quyền thực hiện chức năng này.",
        )
````


## s_0ed6683d0fae44cd — L03

**Câu hỏi:** Where does the web frontend attach the X-CSRF-Token header to outgoing API requests?

**Ý gold (1):**

1. web/src/lib/api-client.ts buildRequestInit sets X-CSRF-Token only for unsafe methods (POST/PUT/PATCH/DELETE) on non-CSRF-exempt paths, using ensureCsrfToken, which returns the cached token or fetches it (deduplicating in-flight requests) from /api/v1/auth/csrf.

**Ngữ cảnh:**

````text
# web/src/lib/api-client.ts L156-172
export function ensureCsrfToken(): Promise<string> {
  if (csrfToken) {
    return Promise.resolve(csrfToken);
  }
  if (!csrfInFlight) {
    csrfInFlight = fetchCsrfToken()
      .then((token) => {
        csrfToken = token;
        return token;
      })
      .finally(() => {
        csrfInFlight = null;
      });
  }
  return csrfInFlight;
}


---

# web/src/lib/api-client.ts L32-35
type CsrfTokenPayload = {
  csrf_token?: unknown;
};


---

# web/src/lib/api-client.ts L177-213
async function fetchCsrfToken(): Promise<string> {
  let response: Response;
  try {
    response = await fetch(buildApiUrl(CSRF_PATH), {
      method: "GET",
      headers: { Accept: "application/json" },
      credentials: "include",
    });
  } catch {
    throw new ApiClientError(
      0,
      "NETWORK_ERROR",
      "Không thể kết nối tới máy chủ.",
    );
  }
  if (!response.ok) {
    throw await toApiError(response);
  }
  if (!isJsonResponse(response)) {
    throw new ApiClientError(
      response.status,
      "API_RESPONSE_INVALID",
      "Máy chủ trả dữ liệu không hợp lệ.",
    );
  }

  const payload = (await response.json()) as CsrfTokenPayload;
  if (typeof payload.csrf_token !== "string" || !payload.csrf_token) {
    throw new ApiClientError(
      response.status,
      "API_RESPONSE_INVALID",
      "Máy chủ trả dữ liệu không hợp lệ.",
    );
  }
  return payload.csrf_token;
}


---

# src/gps_density/auth/router.py L80-88
    def csrf_token(
        response: Response,
        token: str | None = Cookie(default=None, alias=CSRF_COOKIE),
    ) -> CsrfTokenResponse:
        if not token:
            token = generate_opaque_token()
            _set_csrf_cookie(response, token, settings)
        response.headers["Cache-Control"] = "no-store"
        return CsrfTokenResponse(csrf_token=token)

---

# web/src/lib/api-client.ts L173-176
export function clearCsrfToken(): void {
  csrfToken = null;
}


---

# src/gps_density/auth/schemas.py L31-32
class CsrfTokenResponse(BaseModel):
    csrf_token: str

---

# src/gps_density/api/middleware.py L38-86
class CsrfOriginMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, *, allowed_origins: tuple[str, ...]) -> None:
        super().__init__(app)
        self._allowed_origins = frozenset(
            origin.rstrip("/") for origin in allowed_origins
        )

    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        if request.method.upper() not in UNSAFE_METHODS:
            return await call_next(request)

        origin = request.headers.get("Origin")
        if origin is not None and origin.rstrip("/") not in self._allowed_origins:
            return self._security_error(
                request,
                "SECURITY_ORIGIN_INVALID",
                "Nguồn gửi yêu cầu không được phép.",
            )

        if request.url.path in CSRF_EXEMPT_PATHS:
            return await call_next(request)

        cookie_token = request.cookies.get("haft_csrf", "")
        header_token = request.headers.get("X-CSRF-Token", "")
        if (
            not cookie_token
            or not header_token
            or not hmac.compare_digest(cookie_token, header_token)
        ):
            return self._security_error(
                request,
                "SECURITY_CSRF_INVALID",
                "Mã bảo vệ CSRF không hợp lệ.",
            )
        return await call_next(request)

    @staticmethod
    def _security_error(
        request: Request, code: str, message: str
    ) -> JSONResponse:
        request_id = str(getattr(request.state, "request_id", uuid4()))
        return JSONResponse(
            status_code=403,
            content=error_body(code, message, request_id),
        )

---

# src/gps_density/auth/router.py L166-179
def _set_csrf_cookie(
    response: Response,
    token: str,
    settings: AuthSettings,
) -> None:
    response.set_cookie(
        CSRF_COOKIE,
        token,
        max_age=settings.refresh_idle_ttl_seconds,
        path="/api",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )

---

# web/src/lib/api-client.ts L109-134
async function buildRequestInit(
  path: string,
  options: RequestInit,
): Promise<RequestInit> {
  const method = (options.method ?? "GET").toUpperCase();
  const headers = new Headers(options.headers);
  headers.set("Accept", "application/json");

  if (typeof options.body === "string" && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  if (UNSAFE_METHODS.has(method)) {
    if (!CSRF_EXEMPT_PATHS.has(path)) {
      headers.set("X-CSRF-Token", await ensureCsrfToken());
    }
  }

  return {
    ...options,
    method,
    headers,
    credentials: "include",
  };
}


---

# web/src/lib/api-client.ts L144-155
async function performRefresh(): Promise<boolean> {
  try {
    const response = await send(REFRESH_PATH, { method: "POST" });
    if (response.status === 401) {
      clearCsrfToken();
    }
    return response.ok;
  } catch {
    return false;
  }
}


---

# web/src/lib/api-client.ts L42-61
  constructor(
    status: number,
    code: string,
    message: string,
    requestId: string | null = null,
    details: Record<string, unknown> | null = null,
  ) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
    this.details = details;
  }
}

let refreshInFlight: Promise<boolean> | null = null;
let csrfToken: string | null = null;
let csrfInFlight: Promise<string> | null = null;


---

# web/src/features/auth/auth-api.ts L11-20
export async function login(email: string, password: string) {
  clearCsrfToken();
  const response = await apiRequest<AuthResponse>(`${AUTH_ROOT}/login`, {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  await ensureCsrfToken();
  return response;
}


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

# src/gps_density/api/middleware.py L25-35
class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        request_id = _valid_request_id(request.headers.get("X-Request-ID"))
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

---

# web/src/features/operations/operations-api.ts L203-205
function idempotencyHeaders(key: string): Record<string, string> {
  return { "Idempotency-Key": key };
}

---

# src/gps_density/auth/router.py L132-163
def _set_auth_cookies(
    response: Response,
    pair: TokenPair,
    settings: AuthSettings,
    *,
    csrf_token: str | None = None,
) -> None:
    common = {
        "secure": settings.cookie_secure,
        "samesite": "lax",
    }
    response.set_cookie(
        ACCESS_COOKIE,
        pair.access_token,
        max_age=settings.access_ttl_seconds,
        path="/api",
        httponly=True,
        **common,
    )
    response.set_cookie(
        REFRESH_COOKIE,
        pair.refresh_token,
        max_age=settings.refresh_idle_ttl_seconds,
        path="/api/v1/auth",
        httponly=True,
        **common,
    )
    _set_csrf_cookie(
        response,
        csrf_token or generate_opaque_token(),
        settings,
    )

---

# web/src/features/auth/auth-api.ts L29-40
export async function logout() {
  try {
    await apiRequest<void>(`${AUTH_ROOT}/logout`, { method: "POST" });
  } catch (error) {
    if (error instanceof ApiClientError && error.status === 401) {
      clearCsrfToken();
    }
    throw error;
  }
  clearCsrfToken();
}


---

# src/gps_density/core/security.py L58-59
def generate_opaque_token() -> str:
    return secrets.token_urlsafe(32)

---

# web/src/features/auth/auth-api.ts L41-46
export function activate(token: string) {
  return apiRequest<void>(`${AUTH_ROOT}/activate`, {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

---

# web/src/features/operations/status/map-refresh-modal.tsx L24-34
function apiErrorMessage(error: unknown): string {
  if (!(error instanceof ApiClientError)) {
    return "Không thể gửi yêu cầu. Vui lòng thử lại.";
  }
  const prefix = error.status === 409 ? "Xung đột: " : "";
  const requestId = error.status === 503 && error.requestId
    ? ` Mã yêu cầu: ${error.requestId}.`
    : "";
  return `${prefix}${error.message}${requestId}`;
}


---

# web/src/features/auth/auth-api.ts L25-28
export function refresh() {
  return apiRequest<AuthResponse>(`${AUTH_ROOT}/refresh`, { method: "POST" });
}


---

# web/src/config/runtime-config.ts L40-49
export function buildApiUrl(
  path: string,
  apiBaseUrl = getRuntimeConfig().apiBaseUrl,
): string {
  if (path !== API_NAMESPACE && !path.startsWith(`${API_NAMESPACE}/`)) {
    throw new RuntimeConfigError("API path phải nằm trong namespace /api.");
  }
  return `${normalizeApiBaseUrl(apiBaseUrl)}${path.slice(API_NAMESPACE.length)}`;
}


---

# web/src/lib/api-client.ts L62-90
export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  let response = await send(path, options);

  const method = (options.method ?? "GET").toUpperCase();
  if (
    response.status === 401
    && REFRESHABLE_METHODS.has(method)
    && !REFRESH_EXEMPT_PATHS.has(path)
  ) {
    const refreshed = await refreshSession();
    if (refreshed) {
      response = await send(path, options);
    }
  }

  if (!response.ok) {
    throw await toApiError(response);
  }

  if (response.status === 204 || !isJsonResponse(response)) {
    return undefined as T;
  }

  return (await response.json()) as T;
}


---

# web/src/features/auth/auth-api.ts L21-24
export function me() {
  return apiRequest<CurrentUserResponse>(`${AUTH_ROOT}/me`);
}


---

# web/src/lib/api-client.ts L246-248
function isJsonResponse(response: Response): boolean {
  return response.headers.get("Content-Type")?.includes("application/json") ?? false;
}

---

# src/gps_density/auth/router.py L182-203
def _delete_auth_cookies(response: Response, settings: AuthSettings) -> None:
    response.delete_cookie(
        ACCESS_COOKIE,
        path="/api",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )
    response.delete_cookie(
        REFRESH_COOKIE,
        path="/api/v1/auth",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )
    response.delete_cookie(
        CSRF_COOKIE,
        path="/api",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )

---

# src/gps_density/auth/service.py L36-41
class TokenPair:
    access_token: str
    refresh_token: str
    access_expires_at: datetime
    refresh_expires_at: datetime
    principal: Principal

---

# src/gps_density/auth/router.py L206-210
def _auth_response(pair: TokenPair) -> AuthResponse:
    return AuthResponse(
        user=_user_response(pair.principal),
        access_expires_at=pair.access_expires_at,
    )

---

# src/gps_density/api/dependencies.py L12-21
def current_principal(
    request: Request,
    access_token: Annotated[str | None, Cookie(alias="haft_access")] = None,
) -> Principal:
    if not access_token:
        raise ApiError(401, "AUTH_REQUIRED", "Vui lòng đăng nhập.")
    try:
        return request.app.state.auth_service.authenticate_access(access_token)
    except AuthFailure:
        raise ApiError(401, "AUTH_REQUIRED", "Vui lòng đăng nhập.") from None
````


## s_92221b6074d52389 — I10

**Câu hỏi:** If sanitize_audit_changes stops filtering keys by its sensitive-key pattern, which functions that rely on it to redact audit data are affected?

**Ý gold (1):**

1. sanitize_audit_changes and its direct users: sanitize_audit_value (recursion into nested mappings), AccountRepository.create_pending_account, AccountRepository._add_audit, AuthRepository.rotate_refresh, IamRepository.create_system_admin, CommandRepository._write_audit and RoleRepository._add_audit.

**Ngữ cảnh:**

````text
# src/gps_density/iam/audit.py L13-20
def sanitize_audit_changes(
    value: Mapping[str, object],
) -> dict[str, object]:
    return {
        key: sanitize_audit_value(item)
        for key, item in value.items()
        if not SENSITIVE_AUDIT_KEYS.search(key)
    }

---

# src/gps_density/iam/audit.py L23-32
def sanitize_audit_value(value: object) -> object:
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return value[:2_000]
    if isinstance(value, Mapping):
        return sanitize_audit_changes(value)
    if isinstance(value, (list, tuple)):
        return [sanitize_audit_value(item) for item in value]
    return {"type": type(value).__name__}

---

# src/gps_density/operations/command_repository.py L131-135
class AuditChange:
    entity_type: str
    entity_id: str | None
    before: Mapping[str, object]
    after: Mapping[str, object]

---

# src/gps_density/operations/repository.py L2571-2575
    def sanitize_error(self, error: str) -> str:
        sanitized = str(error)
        for secret in self._secret_values:
            sanitized = sanitized.replace(secret, "[REDACTED]")
        return sanitized[:2000]

---

# src/gps_density/eupfin/repository.py L738-742
    def sanitize_error(self, error: str) -> str:
        sanitized = str(error)
        for secret in self._secret_values:
            sanitized = sanitized.replace(secret, "[REDACTED]")
        return sanitized[:2000]

---

# src/gps_density/operations/command_repository.py L996-1022
    def _write_audit(
        self,
        session: Session,
        *,
        actor: OperationActor,
        request_id: str,
        action: str,
        change: AuditChange,
    ) -> None:
        payload = sanitize_audit_changes(
            {
                "actor_id": str(actor.account_id),
                "request_id": request_id,
                "before": _json_safe_mapping(change.before),
                "after": _json_safe_mapping(change.after),
            }
        )
        session.add(
            OperationsAuditLog(
                action=action,
                entity_type=change.entity_type,
                entity_id=change.entity_id,
                actor=actor.email,
                payload=payload,
                created_at=self._clock(),
            )
        )

---

# src/gps_density/accounts/repository.py L714-735
    def _add_audit(
        session: Session,
        *,
        actor_id: UUID | None,
        action: str,
        user_id: UUID,
        changes: dict[str, object],
        now: datetime,
    ) -> None:
        session.add(
            SecurityAuditEvent(
                actor_user_id=actor_id,
                action=action,
                target_type="user",
                target_id=str(user_id),
                result="success",
                request_id=None,
                ip_address=None,
                changes_json=sanitize_audit_changes(changes),
                created_at=now,
            )
        )

---

# src/gps_density/iam/models.py L144-162
class SecurityAuditEvent(Base):
    __tablename__ = "security_audit_events"
    __table_args__ = (
        Index("ix_security_audit_events_created", "created_at", "id"),
        Index("ix_security_audit_events_actor", "actor_user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    actor_user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    target_type: Mapped[str] = mapped_column(String(100), nullable=False)
    target_id: Mapped[str] = mapped_column(String(100), nullable=False)
    result: Mapped[str] = mapped_column(String(50), nullable=False)
    request_id: Mapped[str | None] = mapped_column(String(100))
    ip_address: Mapped[str | None] = mapped_column(String(45))
    changes_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

---

# src/gps_density/roles/repository.py L64-74
class AuditEventView:
    id: int
    actor_user_id: UUID | None
    action: str
    target_type: str
    target_id: str
    result: str
    request_id: str | None
    ip_address: str | None
    changes: dict[str, object]
    created_at: datetime

---

# src/gps_density/roles/router.py L202-214
def _audit_response(event: AuditEventView) -> AuditEventResponse:
    return AuditEventResponse(
        id=event.id,
        actor_user_id=event.actor_user_id,
        action=event.action,
        target_type=event.target_type,
        target_id=event.target_id,
        result=event.result,
        request_id=event.request_id,
        ip_address=event.ip_address,
        changes=event.changes,
        created_at=event.created_at,
    )

---

# src/gps_density/operations/repository.py L86-88
class OperationsCleanupResult:
    deleted_audit_count: int
    deleted_idempotency_count: int

---

# src/gps_density/roles/repository.py L360-381
    def _add_audit(
        session: Session,
        *,
        actor_id: UUID,
        action: str,
        role_id: UUID,
        changes: dict[str, object],
        now: datetime,
    ) -> None:
        session.add(
            SecurityAuditEvent(
                actor_user_id=actor_id,
                action=action,
                target_type="role",
                target_id=str(role_id),
                result="success",
                request_id=None,
                ip_address=None,
                changes_json=sanitize_audit_changes(changes),
                created_at=now,
            )
        )

---

# src/gps_density/operations/command_repository.py L1116-1123
def _run_audit_snapshot(run: BackfillRun) -> dict[str, object]:
    return {
        "status": run.status.value,
        "failed_job_count": run.failed_job_count,
        "finished_at": _json_safe(run.finished_at),
        "cancel_requested_at": _json_safe(run.cancel_requested_at),
        "cancel_requested_by": run.cancel_requested_by,
    }

---

# src/gps_density/roles/router.py L150-176
    def list_audit_events(
        principal: Annotated[
            Principal, Depends(require_permission("audit.view"))
        ],
        actor_user_id: UUID | None = None,
        action: str | None = Query(default=None, max_length=100),
        from_at: datetime | None = Query(default=None, alias="from"),
        to_at: datetime | None = Query(default=None, alias="to"),
        page: int = Query(default=1, ge=1),
        page_size: int = Query(default=20, ge=1, le=100),
    ) -> AuditEventListResponse:
        result = _run_role_operation(
            lambda: role_service.list_audit_events(
                actor_user_id=actor_user_id,
                action=action,
                from_at=from_at,
                to_at=to_at,
                page=page,
                page_size=page_size,
            )
        )
        return AuditEventListResponse(
            items=tuple(_audit_response(item) for item in result.items),
            total=result.total,
            page=result.page,
            page_size=result.page_size,
        )

---

# src/gps_density/roles/schemas.py L53-63
class AuditEventResponse(BaseModel):
    id: int
    actor_user_id: UUID | None
    action: str
    target_type: str
    target_id: str
    result: str
    request_id: str | None
    ip_address: str | None
    changes: dict[str, object]
    created_at: datetime

---

# src/gps_density/roles/repository.py L122-176
    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        if page < 1 or not 1 <= page_size <= 100:
            raise RoleValidationError("AUDIT_PAGINATION_INVALID")
        conditions = []
        if actor_user_id is not None:
            conditions.append(
                SecurityAuditEvent.actor_user_id == actor_user_id
            )
        if action:
            conditions.append(SecurityAuditEvent.action == action.strip())
        if from_at is not None:
            conditions.append(SecurityAuditEvent.created_at >= from_at)
        if to_at is not None:
            conditions.append(SecurityAuditEvent.created_at <= to_at)
        with self._session_factory() as session:
            total = session.scalar(
                select(func.count())
                .select_from(SecurityAuditEvent)
                .where(*conditions)
            )
            rows = session.scalars(
                select(SecurityAuditEvent)
                .where(*conditions)
                .order_by(
                    SecurityAuditEvent.created_at.desc(),
                    SecurityAuditEvent.id.desc(),
                )
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
            items = tuple(
                AuditEventView(
                    id=row.id,
                    actor_user_id=row.actor_user_id,
                    action=row.action,
                    target_type=row.target_type,
                    target_id=row.target_id,
                    result=row.result,
                    request_id=row.request_id,
                    ip_address=row.ip_address,
                    changes=dict(row.changes_json),
                    created_at=row.created_at,
                )
                for row in rows
            )
        return Page(items, int(total or 0), page, page_size)

---

# src/gps_density/operations/models.py L421-433
class OperationsAuditLog(Base):
    __tablename__ = "operations_audit_log"
    __table_args__ = (
        Index("ix_operations_audit_created", "created_at", "id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    entity_type: Mapped[str] = mapped_column(Text, nullable=False)
    entity_id: Mapped[str | None] = mapped_column(Text)
    actor: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

---

# src/gps_density/roles/service.py L31-48
    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        return self._repository.list_audit_events(
            actor_user_id=actor_user_id,
            action=action,
            from_at=from_at,
            to_at=to_at,
            page=page,
            page_size=page_size,
        )

---

# src/gps_density/operations/router.py L318-334
def _idempotency_key(
    value: Annotated[
        str,
        Header(
            alias="Idempotency-Key",
            min_length=8,
            max_length=128,
        ),
    ],
) -> str:
    if not value.isascii():
        raise ApiError(
            422,
            "OPERATIONS_VALIDATION_FAILED",
            "Idempotency-Key phải gồm 8-128 ký tự ASCII.",
        )
    return value

---

# src/gps_density/roles/service.py L116-117
    def _unique_permission_keys(values: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(dict.fromkeys(value.strip() for value in values if value.strip()))

---

# src/gps_density/operations/queries.py L829-830
def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")

---

# web/src/features/dashboard/dashboard-types.ts L2-3
export type AttentionReason = "retry" | "without_gps" | "stale" | "due";

````


## s_edf397b864043758 — I10

**Câu hỏi:** If sanitize_audit_changes stops filtering keys by its sensitive-key pattern, which functions that rely on it to redact audit data are affected?

**Ý gold (1):**

1. sanitize_audit_changes and its direct users: sanitize_audit_value (recursion into nested mappings), AccountRepository.create_pending_account, AccountRepository._add_audit, AuthRepository.rotate_refresh, IamRepository.create_system_admin, CommandRepository._write_audit and RoleRepository._add_audit.

**Ngữ cảnh:**

````text
# src/gps_density/iam/audit.py L13-20
def sanitize_audit_changes(
    value: Mapping[str, object],
) -> dict[str, object]:
    return {
        key: sanitize_audit_value(item)
        for key, item in value.items()
        if not SENSITIVE_AUDIT_KEYS.search(key)
    }

---

# src/gps_density/iam/audit.py L23-32
def sanitize_audit_value(value: object) -> object:
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return value[:2_000]
    if isinstance(value, Mapping):
        return sanitize_audit_changes(value)
    if isinstance(value, (list, tuple)):
        return [sanitize_audit_value(item) for item in value]
    return {"type": type(value).__name__}

---

# src/gps_density/operations/command_repository.py L131-135
class AuditChange:
    entity_type: str
    entity_id: str | None
    before: Mapping[str, object]
    after: Mapping[str, object]

---

# src/gps_density/operations/repository.py L2571-2575
    def sanitize_error(self, error: str) -> str:
        sanitized = str(error)
        for secret in self._secret_values:
            sanitized = sanitized.replace(secret, "[REDACTED]")
        return sanitized[:2000]

---

# src/gps_density/eupfin/repository.py L738-742
    def sanitize_error(self, error: str) -> str:
        sanitized = str(error)
        for secret in self._secret_values:
            sanitized = sanitized.replace(secret, "[REDACTED]")
        return sanitized[:2000]

---

# src/gps_density/operations/command_repository.py L996-1022
    def _write_audit(
        self,
        session: Session,
        *,
        actor: OperationActor,
        request_id: str,
        action: str,
        change: AuditChange,
    ) -> None:
        payload = sanitize_audit_changes(
            {
                "actor_id": str(actor.account_id),
                "request_id": request_id,
                "before": _json_safe_mapping(change.before),
                "after": _json_safe_mapping(change.after),
            }
        )
        session.add(
            OperationsAuditLog(
                action=action,
                entity_type=change.entity_type,
                entity_id=change.entity_id,
                actor=actor.email,
                payload=payload,
                created_at=self._clock(),
            )
        )

---

# src/gps_density/accounts/repository.py L714-735
    def _add_audit(
        session: Session,
        *,
        actor_id: UUID | None,
        action: str,
        user_id: UUID,
        changes: dict[str, object],
        now: datetime,
    ) -> None:
        session.add(
            SecurityAuditEvent(
                actor_user_id=actor_id,
                action=action,
                target_type="user",
                target_id=str(user_id),
                result="success",
                request_id=None,
                ip_address=None,
                changes_json=sanitize_audit_changes(changes),
                created_at=now,
            )
        )

---

# src/gps_density/roles/repository.py L360-381
    def _add_audit(
        session: Session,
        *,
        actor_id: UUID,
        action: str,
        role_id: UUID,
        changes: dict[str, object],
        now: datetime,
    ) -> None:
        session.add(
            SecurityAuditEvent(
                actor_user_id=actor_id,
                action=action,
                target_type="role",
                target_id=str(role_id),
                result="success",
                request_id=None,
                ip_address=None,
                changes_json=sanitize_audit_changes(changes),
                created_at=now,
            )
        )

---

# src/gps_density/auth/repository.py L187-266
    def rotate_refresh(
        self,
        old_token_hash: str,
        *,
        new_access_token_hash: str,
        new_refresh_token_hash: str,
        now: datetime,
        access_ttl_seconds: int,
        refresh_idle_ttl_seconds: int,
    ) -> RotationResult:
        result = RotationResult("invalid")
        with self._session_factory.begin() as session:
            old_token = session.scalar(
                select(AuthRefreshToken)
                .where(AuthRefreshToken.token_hash == old_token_hash)
                .with_for_update()
            )
            if old_token is None:
                return result

            auth_session = session.scalar(
                select(AuthSession)
                .where(AuthSession.id == old_token.session_id)
                .with_for_update()
            )
            if auth_session is None:
                return result

            if old_token.status is not RefreshTokenStatus.ACTIVE:
                self._revoke_family(session, auth_session, now=now)
                session.add(
                    SecurityAuditEvent(
                        actor_user_id=auth_session.user_id,
                        action="auth.refresh.reuse",
                        target_type="auth_session",
                        target_id=str(auth_session.id),
                        result="blocked",
                        request_id=None,
                        ip_address=auth_session.ip_address,
                        changes_json=sanitize_audit_changes(
                            {"reason": "refresh_token_reuse"}
                        ),
                        created_at=now,
                    )
                )
                result = RotationResult("reused")
            elif (
                old_token.expires_at <= now
                or auth_session.idle_expires_at <= now
                or auth_session.absolute_expires_at <= now
            ):
                self._revoke_family(session, auth_session, now=now)
                result = RotationResult("expired")
            elif auth_session.revoked_at is not None:
                self._revoke_family(session, auth_session, now=now)
                result = RotationResult("invalid")
            else:
                user = session.get(User, auth_session.user_id)
                if user is None or user.status is not UserStatus.ACTIVE:
                    self._revoke_family(session, auth_session, now=now)
                    result = RotationResult("invalid")
                else:
                    refresh_expires_at = min(
                        now + timedelta(seconds=refresh_idle_ttl_seconds),
                        auth_session.absolute_expires_at,
                    )
                    access_expires_at = min(
                        now + timedelta(seconds=access_ttl_seconds),
                        refresh_expires_at,
                    )
                    new_refresh_token = AuthRefreshToken(
                        id=uuid4(),
                        session_id=auth_session.id,
                        token_hash=new_refresh_token_hash,
                        status=RefreshTokenStatus.ACTIVE,
                        expires_at=refresh_expires_at,
                        consumed_at=None,
                        revoked_at=None,
                        replaced_by_id=None,
                        created_at=now,

---

# src/gps_density/iam/models.py L144-162
class SecurityAuditEvent(Base):
    __tablename__ = "security_audit_events"
    __table_args__ = (
        Index("ix_security_audit_events_created", "created_at", "id"),
        Index("ix_security_audit_events_actor", "actor_user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    actor_user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    target_type: Mapped[str] = mapped_column(String(100), nullable=False)
    target_id: Mapped[str] = mapped_column(String(100), nullable=False)
    result: Mapped[str] = mapped_column(String(50), nullable=False)
    request_id: Mapped[str | None] = mapped_column(String(100))
    ip_address: Mapped[str | None] = mapped_column(String(45))
    changes_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

---

# src/gps_density/operations/repository.py L160-239
class OperationsRepository:
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        *,
        secret_values: Sequence[str] = (),
    ) -> None:
        self._session_factory = session_factory
        self._secret_values = tuple(
            sorted({value for value in secret_values if value}, key=len, reverse=True)
        )

    def automation_config(self) -> AutomationConfig:
        with self._session_factory() as session:
            settings = session.get(AutomationSettings, 1)
            if settings is None:
                raise RuntimeError("Automation settings are not initialized")
            return AutomationConfig(
                auto_enabled=settings.auto_enabled,
                live_interval_seconds=settings.live_interval_seconds,
                live_overlap_minutes=settings.live_overlap_minutes,
                safety_lag_seconds=settings.safety_lag_seconds,
                live_catchup_threshold_minutes=(
                    settings.live_catchup_threshold_minutes
                ),
                fleet_sync_interval_seconds=settings.fleet_sync_interval_seconds,
                new_vehicle_lookback_hours=settings.new_vehicle_lookback_hours,
                vehicle_inactive_after_missed_syncs=(
                    settings.vehicle_inactive_after_missed_syncs
                ),
                reconciliation_enabled=settings.reconciliation_enabled,
                reconciliation_lookback_days=settings.reconciliation_lookback_days,
                reconciliation_local_time=settings.reconciliation_local_time,
                map_refresh_interval_seconds=settings.map_refresh_interval_seconds,
                provider_max_concurrency=settings.provider_max_concurrency,
                provider_min_request_spacing_seconds=(
                    settings.provider_min_request_spacing_seconds
                ),
                live_priority_burst=settings.live_priority_burst,
                operations_log_retention_days=(
                    settings.operations_log_retention_days
                ),
                version=settings.version,
            )

    def schedule_daily_reconciliation(
        self,
        now: datetime,
        *,
        lookback_days: int,
        local_time: time,
    ) -> int | None:
        if lookback_days <= 0:
            raise ValueError("lookback_days must be greater than zero")
        local_now = now.astimezone(VIETNAM_TZ)
        scheduled_at = datetime.combine(
            local_now.date(),
            local_time,
            tzinfo=VIETNAM_TZ,
        )
        if local_now < scheduled_at:
            return None

        local_day_start = datetime.combine(
            local_now.date(),
            time.min,
            tzinfo=VIETNAM_TZ,
        )
        local_day_end = local_day_start + timedelta(days=1)
        with self._session_factory.begin() as session:
            existing_run_id = session.scalar(
                select(BackfillRun.id)
                .where(
                    BackfillRun.trigger_source
                    == BackfillTriggerSource.RECONCILIATION,
                    BackfillRun.requested_by == "scheduler",
                    BackfillRun.started_at >= local_day_start,
                    BackfillRun.started_at < local_day_end,
                )
                .limit(1)

---

# src/gps_density/operations/command_repository.py L1126-1127
def _json_safe_mapping(value: Mapping[str, object]) -> dict[str, object]:
    return {key: _json_safe(item) for key, item in value.items()}

---

# src/gps_density/operations/command_repository.py L43-45
class OperationActor:
    account_id: UUID
    email: str
````


## s_72e8968fbf39fa8b — T07

**Câu hỏi:** Trace how a request to activate an account with an emailed token is processed, including its rate limit.

**Ý gold (4):**

1. create_auth_router.activate_account
2. → LoginRateLimiter.consume('activation', ip, limit 10 per 900 s)
3. → AccountService.activate (hashes the token)
4. → AccountRepository.activate_by_token.

**Ngữ cảnh:**

````text
# src/gps_density/accounts/schemas.py L62-63
class ActivateAccountRequest(BaseModel):
    token: str = Field(min_length=1, max_length=512)

---

# src/gps_density/auth/router.py L105-127
        def activate_account(
            payload: ActivateAccountRequest,
            request: Request,
        ) -> Response:
            limiter = request.app.state.login_rate_limiter
            client_ip = request.client.host if request.client else None
            if not limiter.consume(
                "activation",
                client_ip,
                now=datetime.now(timezone.utc),
                limit=10,
                window_seconds=900,
            ):
                raise ApiError(
                    429,
                    "AUTH_RATE_LIMITED",
                    "Có quá nhiều yêu cầu. Vui lòng thử lại sau.",
                )
            try:
                account_service.activate(raw_token=payload.token)
            except AccountFailure as error:
                raise ApiError(400, error.code, error.message) from None
            return Response(status_code=204)

---

# src/gps_density/accounts/service.py L124-133
    def activate(self, *, raw_token: str) -> None:
        if not raw_token:
            raise AccountFailure(
                "ACCOUNT_ACTIVATION_INVALID",
                "Liên kết kích hoạt không hợp lệ hoặc đã hết hạn.",
            )
        self._repository.activate_by_token(
            token_hash=hash_token(raw_token, self._token_pepper),
            now=self._now(),
        )

---

# src/gps_density/accounts/repository.py L306-348
    def activate_by_token(self, *, token_hash: str, now: datetime) -> None:
        with self._session_factory.begin() as session:
            token = session.scalar(
                select(AccountActivationToken)
                .where(AccountActivationToken.token_hash == token_hash)
                .with_for_update()
            )
            if (
                token is None
                or token.used_at is not None
                or token.revoked_at is not None
                or token.expires_at <= now
            ):
                raise AccountFailure(
                    "ACCOUNT_ACTIVATION_INVALID",
                    ACTIVATION_INVALID_MESSAGE,
                )
            user = session.scalar(
                select(User).where(User.id == token.user_id).with_for_update()
            )
            if user is None or user.status is not UserStatus.PENDING_ACTIVATION:
                raise AccountFailure(
                    "ACCOUNT_ACTIVATION_INVALID",
                    ACTIVATION_INVALID_MESSAGE,
                )

            token.used_at = now
            user.status = UserStatus.ACTIVE
            user.activated_at = now
            user.disabled_at = None
            user.updated_at = now
            self._revoke_other_activation_tokens(
                session, user.id, token.id, now=now
            )
            self._cancel_pending_activation_mail(session, user.id, now=now)
            self._add_audit(
                session,
                actor_id=None,
                action="account.activate.email",
                user_id=user.id,
                changes={"method": "email"},
                now=now,
            )

---

# web/src/features/admin/admin-api.ts L89-94
export function sendAccountActivation(accountId: string): Promise<void> {
  return apiRequest(`/api/v1/accounts/${accountId}/activation-email`, {
    method: "POST",
  });
}


---

# src/gps_density/accounts/repository.py L688-711
    def _cancel_pending_activation_mail(
        session: Session,
        user_id: UUID,
        *,
        now: datetime,
    ) -> None:
        session.execute(
            update(EmailOutbox)
            .where(
                EmailOutbox.user_id == user_id,
                EmailOutbox.template == "account_activation",
                EmailOutbox.status.in_(
                    (EmailOutboxStatus.PENDING, EmailOutboxStatus.RETRY)
                ),
            )
            .values(
                status=EmailOutboxStatus.FAILED,
                encrypted_payload=None,
                next_attempt_at=None,
                last_error_code="ACTIVATION_SUPERSEDED",
                last_error_message="Email kích hoạt đã được thay thế.",
                updated_at=now,
            )
        )

---

# src/gps_density/accounts/repository.py L669-685
    def _revoke_other_activation_tokens(
        session: Session,
        user_id: UUID,
        used_token_id: UUID,
        *,
        now: datetime,
    ) -> None:
        session.execute(
            update(AccountActivationToken)
            .where(
                AccountActivationToken.user_id == user_id,
                AccountActivationToken.id != used_token_id,
                AccountActivationToken.used_at.is_(None),
                AccountActivationToken.revoked_at.is_(None),
            )
            .values(revoked_at=now)
        )

---

# src/gps_density/accounts/service.py L36-115
class AccountService:
    def __init__(
        self,
        repository: AccountRepository,
        *,
        token_pepper: str,
        activation_ttl_hours: int,
        codec: OutboxPayloadCodec,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._token_pepper = token_pepper
        self._activation_ttl_hours = activation_ttl_hours
        self._codec = codec
        self._now = now or (lambda: datetime.now(timezone.utc))

    def create_account(
        self,
        *,
        actor_id: UUID,
        email: str,
        display_name: str,
        password: str,
        role_ids: tuple[UUID, ...],
    ) -> CreatedAccount:
        unique_role_ids = tuple(dict.fromkeys(role_ids))
        if not unique_role_ids:
            raise AccountValidationError("ACCOUNT_ROLE_REQUIRED")

        clean_display_name = display_name.strip()
        if not clean_display_name or len(clean_display_name) > 200:
            raise AccountValidationError("ACCOUNT_DISPLAY_NAME_INVALID")
        try:
            normalized_email = normalize_email(email)
        except ValueError:
            raise AccountValidationError("ACCOUNT_EMAIL_INVALID") from None
        try:
            password_hash = hash_password(password)
        except PasswordPolicyError:
            raise AccountValidationError("ACCOUNT_PASSWORD_INVALID") from None

        now = self._now()
        raw_token = generate_opaque_token()
        user = self._repository.create_pending_account(
            actor_id=actor_id,
            email=email.strip(),
            normalized_email=normalized_email,
            display_name=clean_display_name,
            password_hash=password_hash,
            role_ids=unique_role_ids,
            token_hash=hash_token(raw_token, self._token_pepper),
            token_expires_at=now
            + timedelta(hours=self._activation_ttl_hours),
            encrypted_payload=self._codec.encrypt(
                {"activation_token": raw_token}
            ),
            now=now,
        )
        return CreatedAccount(
            id=user.id,
            email=user.email,
            display_name=user.display_name,
            status=user.status,
        )

    def list_accounts(
        self,
        *,
        search: str | None,
        status: UserStatus | None,
        role_id: UUID | None,
        page: int,
        page_size: int,
    ) -> Page[AccountSummary]:
        return self._repository.list_accounts(
            search=search,
            status=status,
            role_id=role_id,
            page=page,
            page_size=page_size,

---

# src/gps_density/accounts/repository.py L98-177
class AccountRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def create_pending_account(
        self,
        *,
        actor_id: UUID,
        email: str,
        normalized_email: str,
        display_name: str,
        password_hash: str,
        role_ids: tuple[UUID, ...],
        token_hash: str,
        token_expires_at: datetime,
        encrypted_payload: bytes,
        now: datetime,
    ) -> User:
        try:
            with self._session_factory.begin() as session:
                if session.scalar(
                    select(User.id).where(
                        User.normalized_email == normalized_email
                    )
                ) is not None:
                    raise AccountConflict("ACCOUNT_EMAIL_EXISTS")

                existing_role_ids = set(
                    session.scalars(
                        select(Role.id).where(Role.id.in_(role_ids))
                    ).all()
                )
                if existing_role_ids != set(role_ids):
                    raise AccountValidationError("ACCOUNT_ROLE_NOT_FOUND")
                self._require_system_admin_for_roles(session, actor_id, role_ids)

                user = User(
                    email=email,
                    normalized_email=normalized_email,
                    display_name=display_name,
                    password_hash=password_hash,
                    status=UserStatus.PENDING_ACTIVATION,
                    created_by_id=actor_id,
                    created_at=now,
                    updated_at=now,
                )
                session.add(user)
                session.flush()
                session.add_all(
                    [
                        UserRole(
                            user_id=user.id,
                            role_id=role_id,
                            assigned_by_id=actor_id,
                            assigned_at=now,
                        )
                        for role_id in role_ids
                    ]
                )
                session.add(
                    AccountActivationToken(
                        user_id=user.id,
                        token_hash=token_hash,
                        expires_at=token_expires_at,
                        created_at=now,
                    )
                )
                session.add(
                    EmailOutbox(
                        user_id=user.id,
                        recipient=email,
                        template="account_activation",
                        encrypted_payload=encrypted_payload,
                        status=EmailOutboxStatus.PENDING,
                        attempt_count=0,
                        next_attempt_at=now,
                        created_at=now,
                        updated_at=now,
                    )
                )

---

# src/gps_density/accounts/repository.py L94-95
class AccountFailure(AccountDomainError):
    """Raised for a public account action that must not leak internal state."""

---

# src/gps_density/accounts/service.py L135-148
    def resend_activation(self, *, actor_id: UUID, user_id: UUID) -> None:
        now = self._now()
        raw_token = generate_opaque_token()
        self._repository.resend_activation(
            actor_id=actor_id,
            user_id=user_id,
            token_hash=hash_token(raw_token, self._token_pepper),
            token_expires_at=now
            + timedelta(hours=self._activation_ttl_hours),
            encrypted_payload=self._codec.encrypt(
                {"activation_token": raw_token}
            ),
            now=now,
        )

---

# web/src/features/auth/auth-api.ts L41-46
export function activate(token: string) {
  return apiRequest<void>(`${AUTH_ROOT}/activate`, {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

---

# web/src/features/admin/admin-api.ts L83-88
export function activateAccount(accountId: string): Promise<void> {
  return apiRequest(`/api/v1/accounts/${accountId}/activate`, {
    method: "POST",
  });
}


---

# src/gps_density/auth/schemas.py L31-32
class CsrfTokenResponse(BaseModel):
    csrf_token: str
````


## s_5c7072f9414a704d — I14

**Câu hỏi:** If `RoleRepository.list_audit_events`'s pagination validation changes, which service method is directly affected?

**Ý gold (1):**

1. Its only caller, RoleService.list_audit_events, which passes the page/page_size straight through without validating them itself.

**Ngữ cảnh:**

````text
# src/gps_density/roles/repository.py L122-176
    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        if page < 1 or not 1 <= page_size <= 100:
            raise RoleValidationError("AUDIT_PAGINATION_INVALID")
        conditions = []
        if actor_user_id is not None:
            conditions.append(
                SecurityAuditEvent.actor_user_id == actor_user_id
            )
        if action:
            conditions.append(SecurityAuditEvent.action == action.strip())
        if from_at is not None:
            conditions.append(SecurityAuditEvent.created_at >= from_at)
        if to_at is not None:
            conditions.append(SecurityAuditEvent.created_at <= to_at)
        with self._session_factory() as session:
            total = session.scalar(
                select(func.count())
                .select_from(SecurityAuditEvent)
                .where(*conditions)
            )
            rows = session.scalars(
                select(SecurityAuditEvent)
                .where(*conditions)
                .order_by(
                    SecurityAuditEvent.created_at.desc(),
                    SecurityAuditEvent.id.desc(),
                )
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
            items = tuple(
                AuditEventView(
                    id=row.id,
                    actor_user_id=row.actor_user_id,
                    action=row.action,
                    target_type=row.target_type,
                    target_id=row.target_id,
                    result=row.result,
                    request_id=row.request_id,
                    ip_address=row.ip_address,
                    changes=dict(row.changes_json),
                    created_at=row.created_at,
                )
                for row in rows
            )
        return Page(items, int(total or 0), page, page_size)

---

# src/gps_density/roles/router.py L150-176
    def list_audit_events(
        principal: Annotated[
            Principal, Depends(require_permission("audit.view"))
        ],
        actor_user_id: UUID | None = None,
        action: str | None = Query(default=None, max_length=100),
        from_at: datetime | None = Query(default=None, alias="from"),
        to_at: datetime | None = Query(default=None, alias="to"),
        page: int = Query(default=1, ge=1),
        page_size: int = Query(default=20, ge=1, le=100),
    ) -> AuditEventListResponse:
        result = _run_role_operation(
            lambda: role_service.list_audit_events(
                actor_user_id=actor_user_id,
                action=action,
                from_at=from_at,
                to_at=to_at,
                page=page,
                page_size=page_size,
            )
        )
        return AuditEventListResponse(
            items=tuple(_audit_response(item) for item in result.items),
            total=result.total,
            page=result.page,
            page_size=result.page_size,
        )

---

# src/gps_density/roles/service.py L31-48
    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        return self._repository.list_audit_events(
            actor_user_id=actor_user_id,
            action=action,
            from_at=from_at,
            to_at=to_at,
            page=page,
            page_size=page_size,
        )

---

# src/gps_density/roles/schemas.py L66-70
class AuditEventListResponse(BaseModel):
    items: tuple[AuditEventResponse, ...]
    total: int
    page: int
    page_size: int

---

# src/gps_density/roles/repository.py L77-156
class RoleRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_permissions(self) -> tuple[PermissionView, ...]:
        with self._session_factory() as session:
            rows = session.scalars(
                select(Permission).order_by(Permission.sort_order, Permission.key)
            ).all()
            return tuple(self._permission_view(row) for row in rows)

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

    def get_role(self, role_id: UUID) -> RoleDetail | None:
        with self._session_factory() as session:
            role = session.get(Role, role_id)
            if role is None:
                return None
            return self._role_detail(session, role)

    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        if page < 1 or not 1 <= page_size <= 100:
            raise RoleValidationError("AUDIT_PAGINATION_INVALID")
        conditions = []
        if actor_user_id is not None:
            conditions.append(
                SecurityAuditEvent.actor_user_id == actor_user_id
            )
        if action:
            conditions.append(SecurityAuditEvent.action == action.strip())
        if from_at is not None:
            conditions.append(SecurityAuditEvent.created_at >= from_at)
        if to_at is not None:
            conditions.append(SecurityAuditEvent.created_at <= to_at)
        with self._session_factory() as session:
            total = session.scalar(
                select(func.count())
                .select_from(SecurityAuditEvent)
                .where(*conditions)
            )
            rows = session.scalars(
                select(SecurityAuditEvent)
                .where(*conditions)
                .order_by(
                    SecurityAuditEvent.created_at.desc(),
                    SecurityAuditEvent.id.desc(),

---

# src/gps_density/roles/service.py L12-91
class RoleService:
    def __init__(
        self,
        repository: RoleRepository,
        *,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._now = now or (lambda: datetime.now(timezone.utc))

    def list_roles(self) -> tuple[RoleSummary, ...]:
        return self._repository.list_roles()

    def get_role(self, role_id: UUID) -> RoleDetail | None:
        return self._repository.get_role(role_id)

    def list_permissions(self) -> tuple[PermissionView, ...]:
        return self._repository.list_permissions()

    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        return self._repository.list_audit_events(
            actor_user_id=actor_user_id,
            action=action,
            from_at=from_at,
            to_at=to_at,
            page=page,
            page_size=page_size,
        )

    def create_role(
        self,
        *,
        actor_id: UUID,
        name: str,
        description: str,
        permission_keys: tuple[str, ...],
    ) -> RoleDetail:
        clean_name, normalized_name, clean_description = self._validated_text(
            name, description
        )
        keys = self._unique_permission_keys(permission_keys)
        return self._repository.create_role(
            actor_id=actor_id,
            name=clean_name,
            normalized_name=normalized_name,
            description=clean_description,
            permission_keys=keys,
            now=self._now(),
        )

    def update_role(
        self,
        *,
        actor_id: UUID,
        role_id: UUID,
        name: str,
        description: str,
        permission_keys: tuple[str, ...],
        expected_version: int,
    ) -> RoleDetail:
        if expected_version < 1:
            raise RoleValidationError("ROLE_VERSION_INVALID")
        clean_name, normalized_name, clean_description = self._validated_text(
            name, description
        )
        keys = self._unique_permission_keys(permission_keys)
        return self._repository.update_role(
            actor_id=actor_id,
            role_id=role_id,
            name=clean_name,
            normalized_name=normalized_name,

---

# src/gps_density/roles/router.py L202-214
def _audit_response(event: AuditEventView) -> AuditEventResponse:
    return AuditEventResponse(
        id=event.id,
        actor_user_id=event.actor_user_id,
        action=event.action,
        target_type=event.target_type,
        target_id=event.target_id,
        result=event.result,
        request_id=event.request_id,
        ip_address=event.ip_address,
        changes=event.changes,
        created_at=event.created_at,
    )

---

# src/gps_density/roles/repository.py L64-74
class AuditEventView:
    id: int
    actor_user_id: UUID | None
    action: str
    target_type: str
    target_id: str
    result: str
    request_id: str | None
    ip_address: str | None
    changes: dict[str, object]
    created_at: datetime

---

# src/gps_density/roles/repository.py L360-381
    def _add_audit(
        session: Session,
        *,
        actor_id: UUID,
        action: str,
        role_id: UUID,
        changes: dict[str, object],
        now: datetime,
    ) -> None:
        session.add(
            SecurityAuditEvent(
                actor_user_id=actor_id,
                action=action,
                target_type="role",
                target_id=str(role_id),
                result="success",
                request_id=None,
                ip_address=None,
                changes_json=sanitize_audit_changes(changes),
                created_at=now,
            )
        )

---

# src/gps_density/accounts/repository.py L41-45
class Page(Generic[T]):
    items: tuple[T, ...]
    total: int
    page: int
    page_size: int

---

# src/gps_density/roles/repository.py L32-33
class RoleValidationError(RoleDomainError):
    """Raised when role input references invalid data."""

---

# src/gps_density/roles/router.py L217-230
def _run_role_operation(operation):
    try:
        return operation()
    except RoleDomainError as error:
        message = ERROR_MESSAGES.get(error.code, "Yêu cầu role không hợp lệ.")
        if isinstance(error, RoleConflict):
            status_code = 409
        elif error.code == "ROLE_NOT_FOUND":
            status_code = 404
        elif isinstance(error, RoleValidationError):
            status_code = 422
        else:
            status_code = 400
        raise ApiError(status_code, error.code, message) from None

---

# src/gps_density/eupfin/models.py L52-53
class Base(DeclarativeBase):
    pass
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


## s_a3b423b3706c8946 — I07

**Câu hỏi:** If normalize_driver changes how blank driver names are handled, which map derivation code is affected?

**Ý gold (1):**

1. normalize_driver and its users in map_api/derive.py: _pair_dict and derive_vehicle_day (driver stats, driver-boundary breaks).

**Ngữ cảnh:**

````text
# src/gps_density/map_api/derive.py L31-32
def normalize_driver(value: str | None) -> str:
    return (value or "").strip()

---

# src/gps_density/eupfin/normalize.py L8-31
def normalize_point(
    vehicle_id: int, point: GpsPointPayload, fetched_at: datetime
) -> dict[str, object]:
    location = None
    if -180 <= point.longitude <= 180 and -90 <= point.latitude <= 90:
        location = f"SRID=4326;POINT({point.longitude} {point.latitude})"
    return {
        "vehicle_id": vehicle_id,
        "driver_name": point.driver_name,
        "gps_time": point.gps_time,
        "longitude": point.longitude,
        "latitude": point.latitude,
        "location": location,
        "address": point.address,
        "direction": point.direction,
        "speed_kmh": point.speed_kmh,
        "temperature_1": point.temperature_1,
        "temperature_2": point.temperature_2,
        "car_status": point.car_status,
        "instant_fuel": point.instant_fuel,
        "mile": point.mile,
        "keep_time": point.keep_time,
        "fetched_at": fetched_at,
    }

---

# src/gps_density/map_api/derive.py L203-207
    def flush_route() -> None:
        nonlocal current_part
        if current_part is not None:
            driver_stats[current_part.driver_name].parts.append(current_part)
            current_part = None

---

# src/gps_density/map_api/builder.py L111-112
def sanitize_derivation_error(error: MapDerivationError) -> str:
    return f"{type(error).__name__}: derivation rejected source data"

---

# src/gps_density/map_api/types.py L44-53
class DerivedDensity:
    vehicle_id: int
    gps_date: date
    driver_name: str
    resolution: int
    h3_index: str
    movement_pair_count: int
    estimated_distance_km: float
    first_time: datetime
    last_time: datetime

---

# src/gps_density/map_api/derive.py L171-250
def derive_vehicle_day(
    vehicle_id: int,
    gps_date: date,
    points: Sequence[SourcePoint],
) -> VehicleDayResult:
    ordered_points = tuple(sorted(points, key=lambda point: point.gps_time))
    if not ordered_points:
        return VehicleDayResult(
            vehicle_id=vehicle_id,
            gps_date=gps_date,
            routes=(),
            density=(),
            stops=(),
            summaries=(),
            accepted_pair_count=0,
            skipped_pair_count=0,
            reason_counts={},
        )

    driver_stats: dict[str, _DriverStats] = {}
    for point in ordered_points:
        driver_name = normalize_driver(point.driver_name)
        driver_stats.setdefault(driver_name, _DriverStats()).add_point(point.gps_time)

    reason_counts: Counter[str] = Counter()
    density_accumulators: dict[tuple[str, int, str], _DensityAccumulator] = {}
    stops: list[DerivedStop] = []
    current_part: _RoutePart | None = None
    current_stop: _StopAccumulator | None = None
    accepted_pair_count = 0
    skipped_pair_count = 0

    def flush_route() -> None:
        nonlocal current_part
        if current_part is not None:
            driver_stats[current_part.driver_name].parts.append(current_part)
            current_part = None

    def flush_stop() -> None:
        nonlocal current_stop
        if (
            current_stop is not None
            and current_stop.duration_seconds >= LONG_STOP_BREAK_MINUTES * 60
        ):
            stops.append(
                DerivedStop(
                    vehicle_id=vehicle_id,
                    gps_date=gps_date,
                    driver_name=current_stop.driver_name,
                    stop_sequence=len(stops) + 1,
                    longitude=current_stop.longitude_sum / current_stop.point_count,
                    latitude=current_stop.latitude_sum / current_stop.point_count,
                    start_time=current_stop.start_time,
                    end_time=current_stop.end_time,
                    duration_minutes=current_stop.duration_seconds / 60,
                    source_point_count=current_stop.point_count,
                )
            )
        current_stop = None

    previous = ordered_points[0]
    for current in ordered_points[1:]:
        previous_driver = normalize_driver(previous.driver_name)
        current_driver = normalize_driver(current.driver_name)
        current_stats = driver_stats[current_driver]

        if previous_driver != current_driver:
            flush_route()
            flush_stop()
            reason_counts["driver_boundary"] += 1
            current_stats.skipped_pair_count += 1
            skipped_pair_count += 1
            previous = current
            continue

        previous_dict = _pair_dict(vehicle_id, gps_date, previous)
        current_dict = _pair_dict(vehicle_id, gps_date, current)
        decision = classify_pair(previous_dict, current_dict)
        reason = str(decision["reason"])


---

# src/gps_density/map_api/derive.py L159-168
def _pair_dict(vehicle_id: int, gps_date: date, point: SourcePoint) -> dict[str, object]:
    return {
        "vehicle_plate": str(vehicle_id),
        "driver_name": normalize_driver(point.driver_name),
        "gps_time": point.gps_time,
        "gps_date": gps_date,
        "lon": point.longitude,
        "lat": point.latitude,
        "speed_kmh": point.speed_kmh or 0.0,
    }

---

# src/gps_density/operations/map_worker.py L255-258
def sanitize_map_refresh_error(error: Exception) -> str:
    if isinstance(error, MapDerivationError):
        return sanitize_derivation_error(error)
    return f"{type(error).__name__}: map refresh failed"

---

# src/gps_density/map_api/derive.py L27-28
class MapDerivationError(ValueError):
    """Raised when source data cannot be safely derived."""

---

# src/gps_density/map_api/types.py L71-83
class DerivedSummary:
    vehicle_id: int
    gps_date: date
    driver_name: str
    clean_point_count: int
    route_part_count: int
    accepted_pair_count: int
    skipped_pair_count: int
    estimated_distance_km: float
    moving_duration_minutes: float
    stopped_duration_minutes: float
    first_time: datetime
    last_time: datetime

---

# src/gps_density/map_api/types.py L29-40
class DerivedRoute:
    vehicle_id: int
    gps_date: date
    driver_name: str
    parts: tuple[RoutePart, ...]
    start_time: datetime
    end_time: datetime
    point_count: int
    movement_pair_count: int
    distance_km: float
    duration_minutes: float
    average_speed_kmh: float

---

# src/gps_density/map_api/derive.py L119-135
class _DriverStats:
    clean_point_count: int = 0
    first_time: datetime | None = None
    last_time: datetime | None = None
    parts: list[_RoutePart] = field(default_factory=list)
    accepted_pair_count: int = 0
    skipped_pair_count: int = 0
    distance_m: float = 0.0
    moving_seconds: int = 0
    stopped_seconds: int = 0

    def add_point(self, gps_time: datetime) -> None:
        self.clean_point_count += 1
        if self.first_time is None or gps_time < self.first_time:
            self.first_time = gps_time
        if self.last_time is None or gps_time > self.last_time:
            self.last_time = gps_time

---

# src/gps_density/map_api/types.py L57-67
class DerivedStop:
    vehicle_id: int
    gps_date: date
    driver_name: str
    stop_sequence: int
    longitude: float
    latitude: float
    start_time: datetime
    end_time: datetime
    duration_minutes: float
    source_point_count: int

---

# src/gps_density/eupfin/types.py L40-54
class GpsPointPayload:
    vehicle_no: str
    driver_name: str | None
    longitude: float
    latitude: float
    address: str | None
    direction: float | None
    speed_kmh: float | None
    temperature_1: float | None
    temperature_2: float | None
    gps_time: datetime
    car_status: int | None
    instant_fuel: float | None
    mile: float | None
    keep_time: timedelta | None

---

# src/gps_density/operations/repository.py L1445-1524
    def complete_live_vehicle(
        self,
        vehicle_id: int,
        worker_instance_id: str,
        points: Sequence[GpsPointPayload],
        *,
        covered_until: datetime,
        next_due_at: datetime,
        finished_at: datetime,
        gap_start: datetime | None = None,
        gap_end: datetime | None = None,
    ) -> LiveWriteResult:
        with self._session_factory.begin() as session:
            state = self._running_live_state(
                session,
                vehicle_id,
                worker_instance_id,
            )
            vehicle = session.get(Vehicle, vehicle_id)
            if vehicle is None:
                raise ValueError(f"Unknown vehicle: {vehicle_id}")
            mismatched = {
                point.vehicle_no
                for point in points
                if point.vehicle_no != vehicle.plate_number
            }
            if mismatched:
                raise ValueError(
                    f"GPS payload does not match vehicle {vehicle.plate_number}"
                )

            rows = tuple(
                normalize_point(vehicle_id, point, finished_at)
                for point in points
            )
            changed_times = self._upsert_changed_gps_points(session, rows)
            changed_dates = tuple(
                sorted(
                    {
                        gps_time.astimezone(VIETNAM_TZ).date()
                        for gps_time in changed_times
                    }
                )
            )
            self._dirty_map_dates(
                session,
                vehicle_id,
                changed_dates,
                finished_at,
            )
            latest_gps_time = self._update_latest_position(
                session,
                vehicle_id,
                points,
                changed_times,
                finished_at,
            )
            reconciliation_run_id = self._enqueue_reconciliation_gap(
                session,
                vehicle_id,
                gap_start,
                gap_end,
                finished_at,
            )
            self._complete_live_checkpoint(
                session,
                state,
                worker_instance_id,
                covered_until,
                next_due_at,
                latest_gps_time,
                finished_at,
                vehicle_active=vehicle.is_active,
            )
            return LiveWriteResult(
                points_received=len(points),
                points_changed=len(changed_times),
                changed_dates=changed_dates,
                latest_gps_time=latest_gps_time,
                reconciliation_run_id=reconciliation_run_id,

---

# src/gps_density/map_api/types.py L20-25
class SourcePoint:
    gps_time: datetime
    longitude: float
    latitude: float
    driver_name: str | None
    speed_kmh: float | None

---

# src/gps_density/map_api/types.py L87-96
class VehicleDayResult:
    vehicle_id: int
    gps_date: date
    routes: tuple[DerivedRoute, ...]
    density: tuple[DerivedDensity, ...]
    stops: tuple[DerivedStop, ...]
    summaries: tuple[DerivedSummary, ...]
    accepted_pair_count: int
    skipped_pair_count: int
    reason_counts: dict[str, int]

---

# src/gps_density/map_api/derive.py L139-156
class _DensityAccumulator:
    pair_count: int = 0
    distance_km: float = 0.0
    first_time: datetime | None = None
    last_time: datetime | None = None

    def add(
        self,
        distance_km: float,
        first_time: datetime,
        last_time: datetime,
    ) -> None:
        self.pair_count += 1
        self.distance_km += distance_km
        if self.first_time is None or first_time < self.first_time:
            self.first_time = first_time
        if self.last_time is None or last_time > self.last_time:
            self.last_time = last_time

---

# src/gps_density/operations/repository.py L144-147
class ReconciliationWriteResult:
    points_received: int
    points_changed: int
    changed_dates: tuple[date, ...]
````


## s_e60f5e5aa6fad696 — T09

**Câu hỏi:** Trace creating a new role through the API, from the HTTP endpoint down to the audit event being written.

**Ý gold (5):**

1. create_roles_router.create_role
2. → _run_role_operation (runs the lambda, maps domain errors)
3. → RoleService.create_role (validates name/description, dedupes permission keys)
4. → RoleRepository.create_role (checks permissions, inserts Role and RolePermission rows)
5. → RoleRepository._add_audit with action 'role.create'.

**Ngữ cảnh:**

````text
# src/gps_density/roles/router.py L150-176
    def list_audit_events(
        principal: Annotated[
            Principal, Depends(require_permission("audit.view"))
        ],
        actor_user_id: UUID | None = None,
        action: str | None = Query(default=None, max_length=100),
        from_at: datetime | None = Query(default=None, alias="from"),
        to_at: datetime | None = Query(default=None, alias="to"),
        page: int = Query(default=1, ge=1),
        page_size: int = Query(default=20, ge=1, le=100),
    ) -> AuditEventListResponse:
        result = _run_role_operation(
            lambda: role_service.list_audit_events(
                actor_user_id=actor_user_id,
                action=action,
                from_at=from_at,
                to_at=to_at,
                page=page,
                page_size=page_size,
            )
        )
        return AuditEventListResponse(
            items=tuple(_audit_response(item) for item in result.items),
            total=result.total,
            page=result.page,
            page_size=result.page_size,
        )

---

# src/gps_density/roles/router.py L202-214
def _audit_response(event: AuditEventView) -> AuditEventResponse:
    return AuditEventResponse(
        id=event.id,
        actor_user_id=event.actor_user_id,
        action=event.action,
        target_type=event.target_type,
        target_id=event.target_id,
        result=event.result,
        request_id=event.request_id,
        ip_address=event.ip_address,
        changes=event.changes,
        created_at=event.created_at,
    )

---

# src/gps_density/roles/repository.py L64-74
class AuditEventView:
    id: int
    actor_user_id: UUID | None
    action: str
    target_type: str
    target_id: str
    result: str
    request_id: str | None
    ip_address: str | None
    changes: dict[str, object]
    created_at: datetime

---

# src/gps_density/roles/repository.py L360-381
    def _add_audit(
        session: Session,
        *,
        actor_id: UUID,
        action: str,
        role_id: UUID,
        changes: dict[str, object],
        now: datetime,
    ) -> None:
        session.add(
            SecurityAuditEvent(
                actor_user_id=actor_id,
                action=action,
                target_type="role",
                target_id=str(role_id),
                result="success",
                request_id=None,
                ip_address=None,
                changes_json=sanitize_audit_changes(changes),
                created_at=now,
            )
        )

---

# src/gps_density/roles/service.py L31-48
    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        return self._repository.list_audit_events(
            actor_user_id=actor_user_id,
            action=action,
            from_at=from_at,
            to_at=to_at,
            page=page,
            page_size=page_size,
        )

---

# src/gps_density/roles/schemas.py L53-63
class AuditEventResponse(BaseModel):
    id: int
    actor_user_id: UUID | None
    action: str
    target_type: str
    target_id: str
    result: str
    request_id: str | None
    ip_address: str | None
    changes: dict[str, object]
    created_at: datetime

---

# src/gps_density/roles/repository.py L122-176
    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        if page < 1 or not 1 <= page_size <= 100:
            raise RoleValidationError("AUDIT_PAGINATION_INVALID")
        conditions = []
        if actor_user_id is not None:
            conditions.append(
                SecurityAuditEvent.actor_user_id == actor_user_id
            )
        if action:
            conditions.append(SecurityAuditEvent.action == action.strip())
        if from_at is not None:
            conditions.append(SecurityAuditEvent.created_at >= from_at)
        if to_at is not None:
            conditions.append(SecurityAuditEvent.created_at <= to_at)
        with self._session_factory() as session:
            total = session.scalar(
                select(func.count())
                .select_from(SecurityAuditEvent)
                .where(*conditions)
            )
            rows = session.scalars(
                select(SecurityAuditEvent)
                .where(*conditions)
                .order_by(
                    SecurityAuditEvent.created_at.desc(),
                    SecurityAuditEvent.id.desc(),
                )
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
            items = tuple(
                AuditEventView(
                    id=row.id,
                    actor_user_id=row.actor_user_id,
                    action=row.action,
                    target_type=row.target_type,
                    target_id=row.target_id,
                    result=row.result,
                    request_id=row.request_id,
                    ip_address=row.ip_address,
                    changes=dict(row.changes_json),
                    created_at=row.created_at,
                )
                for row in rows
            )
        return Page(items, int(total or 0), page, page_size)

---

# src/gps_density/accounts/repository.py L714-735
    def _add_audit(
        session: Session,
        *,
        actor_id: UUID | None,
        action: str,
        user_id: UUID,
        changes: dict[str, object],
        now: datetime,
    ) -> None:
        session.add(
            SecurityAuditEvent(
                actor_user_id=actor_id,
                action=action,
                target_type="user",
                target_id=str(user_id),
                result="success",
                request_id=None,
                ip_address=None,
                changes_json=sanitize_audit_changes(changes),
                created_at=now,
            )
        )

---

# src/gps_density/operations/command_repository.py L131-135
class AuditChange:
    entity_type: str
    entity_id: str | None
    before: Mapping[str, object]
    after: Mapping[str, object]

---

# src/gps_density/roles/schemas.py L66-70
class AuditEventListResponse(BaseModel):
    items: tuple[AuditEventResponse, ...]
    total: int
    page: int
    page_size: int

---

# src/gps_density/operations/command_repository.py L996-1022
    def _write_audit(
        self,
        session: Session,
        *,
        actor: OperationActor,
        request_id: str,
        action: str,
        change: AuditChange,
    ) -> None:
        payload = sanitize_audit_changes(
            {
                "actor_id": str(actor.account_id),
                "request_id": request_id,
                "before": _json_safe_mapping(change.before),
                "after": _json_safe_mapping(change.after),
            }
        )
        session.add(
            OperationsAuditLog(
                action=action,
                entity_type=change.entity_type,
                entity_id=change.entity_id,
                actor=actor.email,
                payload=payload,
                created_at=self._clock(),
            )
        )

---

# src/gps_density/eupfin/types.py L26-29
class BackfillTriggerSource(str, Enum):
    MANUAL = "manual"
    RECONCILIATION = "reconciliation"
    OPERATIONS = "operations"

---

# src/gps_density/roles/service.py L12-91
class RoleService:
    def __init__(
        self,
        repository: RoleRepository,
        *,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._now = now or (lambda: datetime.now(timezone.utc))

    def list_roles(self) -> tuple[RoleSummary, ...]:
        return self._repository.list_roles()

    def get_role(self, role_id: UUID) -> RoleDetail | None:
        return self._repository.get_role(role_id)

    def list_permissions(self) -> tuple[PermissionView, ...]:
        return self._repository.list_permissions()

    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        return self._repository.list_audit_events(
            actor_user_id=actor_user_id,
            action=action,
            from_at=from_at,
            to_at=to_at,
            page=page,
            page_size=page_size,
        )

    def create_role(
        self,
        *,
        actor_id: UUID,
        name: str,
        description: str,
        permission_keys: tuple[str, ...],
    ) -> RoleDetail:
        clean_name, normalized_name, clean_description = self._validated_text(
            name, description
        )
        keys = self._unique_permission_keys(permission_keys)
        return self._repository.create_role(
            actor_id=actor_id,
            name=clean_name,
            normalized_name=normalized_name,
            description=clean_description,
            permission_keys=keys,
            now=self._now(),
        )

    def update_role(
        self,
        *,
        actor_id: UUID,
        role_id: UUID,
        name: str,
        description: str,
        permission_keys: tuple[str, ...],
        expected_version: int,
    ) -> RoleDetail:
        if expected_version < 1:
            raise RoleValidationError("ROLE_VERSION_INVALID")
        clean_name, normalized_name, clean_description = self._validated_text(
            name, description
        )
        keys = self._unique_permission_keys(permission_keys)
        return self._repository.update_role(
            actor_id=actor_id,
            role_id=role_id,
            name=clean_name,
            normalized_name=normalized_name,

---

# src/gps_density/operations/command_repository.py L139-145
class CommandResult:
    resource_type: str
    resource_id: str
    response_status_code: int
    response_body: Mapping[str, object]
    audit_change: AuditChange | None
    replayed: bool = False

---

# src/gps_density/operations/schemas.py L95-98
class CreateRunRequest(ScopeRequest):
    from_date: date
    to_date: date
    build_map_after: bool

---

# web/src/features/operations/runs/run-form-modal.tsx L48-58
function apiErrorMessage(error: unknown): string {
  if (!(error instanceof ApiClientError)) {
    return "Không thể tạo lần chạy. Vui lòng thử lại.";
  }
  const prefix = error.status === 409 ? "Xung đột: " : "";
  const requestId = error.status === 503 && error.requestId
    ? ` Mã yêu cầu: ${error.requestId}.`
    : "";
  return `${prefix}${error.message}${requestId}`;
}


---

# web/src/features/dashboard/dashboard-types.ts L2-3
export type AttentionReason = "retry" | "without_gps" | "stale" | "due";


---

# src/gps_density/dashboard/queries.py L244-258
        def append_error(
            source: str,
            entity_id: object,
            occurred_at: datetime,
            message: str,
        ) -> None:
            candidates.append(
                {
                    "source": source,
                    "entity_id": str(entity_id) if entity_id is not None else None,
                    "occurred_at": _iso(occurred_at),
                    "message": _clean_error(message),
                    "_sort_at": occurred_at,
                }
            )

---

# web/src/features/admin/admin-api.ts L118-124
export function createRole(input: RoleInput): Promise<RoleDetail> {
  return apiRequest("/api/v1/roles", {
    method: "POST",
    body: JSON.stringify(input),
  });
}


---

# src/gps_density/map_api/builder.py L43-43
    def requeue_failed(self, from_date: date, to_date: date) -> int: ...
````


## s_a9e2ee8de27ce88e — T01

**Câu hỏi:** Trace a login request from the HTTP endpoint down to password verification. Which functions are involved?

**Ý gold (4):**

1. create_auth_router.login
2. → _login_with_rate_limit (IP block check, record failure/success)
3. → AuthService.login
4. → verify_password (argon2) and repository.record_login_failure on a wrong password.

**Ngữ cảnh:**

````text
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

# web/src/features/auth/auth-api.ts L11-20
export async function login(email: string, password: string) {
  clearCsrfToken();
  const response = await apiRequest<AuthResponse>(`${AUTH_ROOT}/login`, {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  await ensureCsrfToken();
  return response;
}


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

# src/gps_density/auth/schemas.py L9-11
class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=1, max_length=128)

---

# src/gps_density/auth/router.py L41-48
    def login(
        payload: LoginRequest,
        request: Request,
        response: Response,
    ) -> AuthResponse:
        pair = _login_with_rate_limit(request, payload)
        _set_auth_cookies(response, pair, settings)
        return _auth_response(pair)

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

# src/gps_density/core/security.py L51-55
def verify_password(value: str, encoded: str) -> bool:
    try:
        return _PASSWORD_HASHER.verify(encoded, value)
    except (InvalidHashError, VerificationError):
        return False

---

# web/src/features/auth/login-page.tsx L45-124
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextErrors: FieldErrors = {};
    const cleanEmail = email.trim();

    if (!cleanEmail) {
      nextErrors.email = "Vui lòng nhập email.";
    }
    if (!password) {
      nextErrors.password = "Vui lòng nhập mật khẩu.";
    }

    setFieldErrors(nextErrors);
    setFormError(null);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }

    setSubmitting(true);
    try {
      await auth.login(cleanEmail, password);
      navigate(returnTo, { replace: true });
    } catch (error) {
      setFormError(
        error instanceof ApiClientError
          ? error.message
          : "Không thể đăng nhập vào lúc này.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-panel" aria-labelledby="login-title">
        <header className="auth-header">
          <div className="brand-mark" aria-hidden="true">H</div>
          <div>
            <p className="brand-name">HAFT Fleet</p>
            <p className="brand-context">Quản lý vận hành đội xe</p>
          </div>
        </header>

        <div className="auth-heading">
          <h1 id="login-title">Đăng nhập</h1>
          <p>Sử dụng email công việc đã được quản trị viên cấp.</p>
        </div>

        <form className="auth-form" onSubmit={handleSubmit} noValidate>
          <label className="auth-field">
            <span>Email</span>
            <input
              type="email"
              name="email"
              autoComplete="username"
              value={email}
              aria-invalid={Boolean(fieldErrors.email)}
              aria-describedby={fieldErrors.email ? "email-error" : undefined}
              onChange={(event) => setEmail(event.target.value)}
            />
            {fieldErrors.email ? (
              <small id="email-error" className="field-error">
                {fieldErrors.email}
              </small>
            ) : null}
          </label>

          <label className="auth-field">
            <span>Mật khẩu</span>
            <span className="password-input">
              <input
                type={showPassword ? "text" : "password"}
                name="password"
                autoComplete="current-password"
                value={password}
                aria-invalid={Boolean(fieldErrors.password)}
                aria-describedby={fieldErrors.password ? "password-error" : undefined}
                onChange={(event) => setPassword(event.target.value)}
              />

---

# web/src/features/auth/login-page.tsx L10-14
type FieldErrors = {
  email?: string;
  password?: string;
};


---

# src/gps_density/api/middleware.py L45-76
    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        if request.method.upper() not in UNSAFE_METHODS:
            return await call_next(request)

        origin = request.headers.get("Origin")
        if origin is not None and origin.rstrip("/") not in self._allowed_origins:
            return self._security_error(
                request,
                "SECURITY_ORIGIN_INVALID",
                "Nguồn gửi yêu cầu không được phép.",
            )

        if request.url.path in CSRF_EXEMPT_PATHS:
            return await call_next(request)

        cookie_token = request.cookies.get("haft_csrf", "")
        header_token = request.headers.get("X-CSRF-Token", "")
        if (
            not cookie_token
            or not header_token
            or not hmac.compare_digest(cookie_token, header_token)
        ):
            return self._security_error(
                request,
                "SECURITY_CSRF_INVALID",
                "Mã bảo vệ CSRF không hợp lệ.",
            )
        return await call_next(request)

---

# src/gps_density/api/dependencies.py L12-21
def current_principal(
    request: Request,
    access_token: Annotated[str | None, Cookie(alias="haft_access")] = None,
) -> Principal:
    if not access_token:
        raise ApiError(401, "AUTH_REQUIRED", "Vui lòng đăng nhập.")
    try:
        return request.app.state.auth_service.authenticate_access(access_token)
    except AuthFailure:
        raise ApiError(401, "AUTH_REQUIRED", "Vui lòng đăng nhập.") from None

---

# web/src/lib/api-client.ts L177-213
async function fetchCsrfToken(): Promise<string> {
  let response: Response;
  try {
    response = await fetch(buildApiUrl(CSRF_PATH), {
      method: "GET",
      headers: { Accept: "application/json" },
      credentials: "include",
    });
  } catch {
    throw new ApiClientError(
      0,
      "NETWORK_ERROR",
      "Không thể kết nối tới máy chủ.",
    );
  }
  if (!response.ok) {
    throw await toApiError(response);
  }
  if (!isJsonResponse(response)) {
    throw new ApiClientError(
      response.status,
      "API_RESPONSE_INVALID",
      "Máy chủ trả dữ liệu không hợp lệ.",
    );
  }

  const payload = (await response.json()) as CsrfTokenPayload;
  if (typeof payload.csrf_token !== "string" || !payload.csrf_token) {
    throw new ApiClientError(
      response.status,
      "API_RESPONSE_INVALID",
      "Máy chủ trả dữ liệu không hợp lệ.",
    );
  }
  return payload.csrf_token;
}


---

# src/gps_density/auth/router.py L91-100
    def me(
        request: Request,
        access_token: str | None = Cookie(default=None, alias=ACCESS_COOKIE),
    ) -> CurrentUserResponse:
        if not access_token:
            raise ApiError(401, "AUTH_REQUIRED", "Vui lòng đăng nhập.")
        principal = _run_auth_operation(
            lambda: _auth_service(request).authenticate_access(access_token)
        )
        return CurrentUserResponse(user=_user_response(principal))

---

# src/gps_density/auth/service.py L196-201
    def _raise_invalid_credentials() -> None:
        raise AuthFailure(
            "AUTH_INVALID_CREDENTIALS",
            "Email hoặc mật khẩu không đúng.",
            401,
        )

---

# src/gps_density/auth/service.py L64-126
    def login(
        self,
        email: str,
        password: str,
        *,
        client: ClientContext,
    ) -> TokenPair:
        now = self._clock()
        try:
            normalized_email = normalize_email(email)
        except ValueError:
            self._raise_invalid_credentials()

        user = self._repository.find_user_for_login(normalized_email)
        password_matches = user is not None and verify_password(
            password, user.password_hash
        )
        account_can_login = (
            user is not None
            and user.status is UserStatus.ACTIVE
            and (user.locked_until is None or user.locked_until <= now)
        )
        if not password_matches or not account_can_login:
            if (
                user is not None
                and user.status is UserStatus.ACTIVE
                and not password_matches
                and (user.locked_until is None or user.locked_until <= now)
            ):
                self._repository.record_login_failure(
                    user.id,
                    now=now,
                    window_seconds=self._settings.login_window_seconds,
                    max_failures=self._settings.login_max_failures,
                    lock_seconds=self._settings.login_lock_seconds,
                )
            self._raise_invalid_credentials()

        assert user is not None
        access_token = generate_opaque_token()
        refresh_token = generate_opaque_token()
        session = self._repository.create_session(
            user.id,
            access_token_hash=self._token_hash(access_token),
            refresh_token_hash=self._token_hash(refresh_token),
            now=now,
            access_ttl_seconds=self._settings.access_ttl_seconds,
            refresh_idle_ttl_seconds=self._settings.refresh_idle_ttl_seconds,
            session_absolute_ttl_seconds=(
                self._settings.session_absolute_ttl_seconds
            ),
            ip_address=client.ip_address,
            user_agent=client.user_agent,
        )
        if session is None:
            self._raise_invalid_credentials()
        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            access_expires_at=session.access_expires_at,
            refresh_expires_at=session.refresh_expires_at,
            principal=self._principal(session.identity),
        )
````


## s_7c0640e49e048238 — H18

**Câu hỏi:** How does the frontend's operations polling hook react when the live-update connection status switches to fallback mode?

**Ý gold (4):**

1. useOperationsPolling has an effect on live.status: when it changes to 'fallback' from a different status it immediately calls the current run() (an immediate refresh).
2. After each request finishes, if the tab is visible and liveStatusRef is still 'fallback', it schedules another run() after intervalMs (default 10 000 ms), and the timer callback runs only if the status is still 'fallback'.
3. Outside fallback no interval polling happens
4. it refreshes only on operationsRevision changes.

**Ngữ cảnh:**

````text
# web/src/app/live-updates.tsx L8-9
export type LiveStatus = "connecting" | "live" | "reconnecting" | "fallback";


---

# web/src/app/live-updates.tsx L10-24
export type LiveUpdates = {
  status: LiveStatus;
  vehiclesRevision: number;
  operationsRevision: number;
};

const OFFLINE: LiveUpdates = {
  status: "fallback",
  vehiclesRevision: 0,
  operationsRevision: 0,
};

export const LiveUpdatesContext = createContext<LiveUpdates>(OFFLINE);
const BACKOFF_MS = [1_000, 2_000, 5_000, 10_000, 30_000];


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

# web/src/features/operations/use-operations-polling.ts L41-120
export function useOperationsPolling<T>(
  load: (signal: AbortSignal) => Promise<T>,
  options: OperationsPollingOptions = {},
): OperationsPollingResult<T> {
  const live = useLiveUpdates();
  const liveStatusRef = useRef(live.status);
  liveStatusRef.current = live.status;
  const previousLiveStatus = useRef(live.status);
  const previousRevision = useRef(live.operationsRevision);
  const {
    enabled = true,
    intervalMs = DEFAULT_INTERVAL_MS,
    refreshKey,
  } = options;
  const loadRef = useRef(load);
  const requestRef = useRef<(() => void) | null>(null);
  const dataRef = useRef<T | null>(null);
  const updatedAtRef = useRef<Date | null>(null);
  const [state, setState] = useState<OperationsPollingState<T>>({
    status: "loading",
    data: null,
    error: null,
    updatedAt: null,
  });

  useEffect(() => {
    loadRef.current = load;
  }, [load]);

  useEffect(() => {
    if (!enabled) {
      requestRef.current = null;
      return undefined;
    }

    dataRef.current = null;
    updatedAtRef.current = null;
    setState({ status: "loading", data: null, error: null, updatedAt: null });

    let disposed = false;
    let inFlight = false;
    let rerunRequested = false;
    let timerId: ReturnType<typeof setTimeout> | null = null;
    let controller: AbortController | null = null;

    const clearTimer = () => {
      if (timerId !== null) {
        clearTimeout(timerId);
        timerId = null;
      }
    };

    const run = () => {
      if (disposed || document.visibilityState !== "visible") {
        return;
      }
      if (inFlight) {
        rerunRequested = true;
        return;
      }

      clearTimer();
      inFlight = true;
      controller = new AbortController();

      if (dataRef.current !== null && updatedAtRef.current !== null) {
        setState({
          status: "refreshing",
          data: dataRef.current,
          error: null,
          updatedAt: updatedAtRef.current,
        });
      } else {
        setState({ status: "loading", data: null, error: null, updatedAt: null });
      }

      void loadRef
        .current(controller.signal)
        .then((data) => {
          if (disposed) {

---

# web/src/features/operations/use-operations-polling.ts L6-12
export type OperationsPollingState<T> =
  | { status: "loading"; data: null; error: null; updatedAt: null }
  | { status: "ready"; data: T; error: null; updatedAt: Date }
  | { status: "refreshing"; data: T; error: null; updatedAt: Date }
  | { status: "stale"; data: T; error: ApiClientError; updatedAt: Date }
  | { status: "error"; data: null; error: ApiClientError; updatedAt: null };


---

# web/src/features/operations/status/operations-status-tab.tsx L52-131
export function OperationsStatusTab() {
  const auth = useAuth();
  const polling = useOperationsPolling(async (signal) => {
    const [overview, workers] = await Promise.all([
      operationsApi.getOverview(signal),
      operationsApi.getWorkers(signal),
    ]);
    return { overview, workers };
  });
  const [controlRequest, setControlRequest] = useState<ControlRequest | null>(null);
  const [controlOverrides, setControlOverrides] = useState<
    Partial<Record<WorkerType, WorkerControl>>
  >({});
  const [controlBusy, setControlBusy] = useState<WorkerType | null>(null);
  const [controlError, setControlError] = useState<string | null>(null);
  const [showFleetSync, setShowFleetSync] = useState(false);
  const [showMapRefresh, setShowMapRefresh] = useState(false);
  const [notification, setNotification] = useState<string | null>(null);

  const overview = polling.data?.overview ?? null;
  const controls = useMemo(() => {
    if (!overview) {
      return null;
    }
    const ingestionOverride = controlOverrides.ingestion;
    const mapOverride = controlOverrides.map;
    return {
      ingestion: ingestionOverride
        && ingestionOverride.version >= overview.worker_controls.ingestion.version
        ? ingestionOverride
        : overview.worker_controls.ingestion,
      map: mapOverride && mapOverride.version >= overview.worker_controls.map.version
        ? mapOverride
        : overview.worker_controls.map,
    };
  }, [controlOverrides, overview]);

  if (polling.status === "loading") {
    return <StatusMessage kind="loading" title="Đang tải trạng thái vận hành..." />;
  }
  if (polling.status === "error") {
    return (
      <StatusMessage
        kind="error"
        title="Không tải được trạng thái vận hành"
        message={polling.error.message}
        onRetry={polling.refresh}
      />
    );
  }
  if (!overview || !controls || !polling.data) {
    return <StatusMessage kind="empty" title="Chưa có dữ liệu vận hành" />;
  }

  const handleControlConfirm = async () => {
    if (!controlRequest || controlBusy) {
      return;
    }
    const current = controls[controlRequest.workerType];
    setControlBusy(controlRequest.workerType);
    setControlError(null);
    try {
      const updated = await operationsApi.setWorkerControl(
        controlRequest.workerType,
        { version: current.version, action: controlRequest.action },
      );
      setControlOverrides((existing) => ({
        ...existing,
        [controlRequest.workerType]: updated,
      }));
      setNotification(
        updated.status === "draining"
          ? "Worker đang hoàn tất công việc trước khi tạm dừng."
          : "Đã cập nhật trạng thái tiếp nhận của worker.",
      );
      setControlRequest(null);
      polling.refresh();
    } catch (error) {
      setControlError(mutationErrorMessage(error));
    } finally {

---

# web/src/features/operations/operations-page.tsx L26-81
export function OperationsPage() {
  const live = useLiveUpdates();
  const [searchParams] = useSearchParams();
  const requestedTab = searchParams.get("tab");
  const activeKey: OperationsTabKey = isOperationsTab(requestedTab)
    ? requestedTab
    : "status";
  const activeTab = OPERATIONS_TABS.find((tab) => tab.key === activeKey)!;

  return (
    <section className="operations-page" aria-labelledby="operations-title">
      <header className="operations-page-header">
        <h1 id="operations-title">Vận hành</h1>
        <span
          className="operations-connection"
          data-state={live.status}
          data-testid="operations-connection"
          role="status"
          aria-live="polite"
        >
          {live.status === "live" ? "Đang cập nhật" : live.status === "fallback"
            ? "Cập nhật định kỳ" : live.status === "reconnecting"
              ? "Kết nối lại" : "Đang kết nối"}
        </span>
      </header>

      <nav className="operations-tabs" aria-label="Khu vực vận hành" role="tablist">
        {OPERATIONS_TABS.map((tab) => (
          <Link
            aria-controls={`operations-panel-${tab.key}`}
            aria-selected={tab.key === activeKey}
            className={tab.key === activeKey ? "is-active" : undefined}
            id={`operations-tab-${tab.key}`}
            key={tab.key}
            role="tab"
            to={`/operations?tab=${tab.key}`}
          >
            {tab.label}
          </Link>
        ))}
      </nav>

      <div
        aria-labelledby={`operations-tab-${activeTab.key}`}
        className="operations-tab-panel"
        id={`operations-panel-${activeTab.key}`}
        role="tabpanel"
      >
        <h2>{activeTab.heading}</h2>
        {activeTab.key === "status" ? <OperationsStatusTab /> : null}
        {activeTab.key === "runs" ? <RunsTab /> : null}
        {activeTab.key === "settings" ? <OperationsSettingsTab /> : null}
      </div>
    </section>
  );
}

---

# web/src/app/live-updates.tsx L134-136
export function useLiveUpdates(): LiveUpdates {
  return useContext(LiveUpdatesContext);
}

---

# web/src/features/operations/operations-types.ts L24-29
export type FleetSyncStatus =
  | "pending"
  | "running"
  | "retry"
  | "completed"
  | "failed";

---

# src/gps_density/operations/dispatcher.py L57-59
    def _record_live(self, live_result: object) -> None:
        if live_result.claimed:
            self._consecutive_live_claims += 1

---

# web/src/features/operations/status/operations-status-tab.tsx L28-40
type ControlRequest = {
  workerType: WorkerType;
  action: WorkerAction;
};

const FLEET_STATUS_COPY: Record<FleetSyncStatus, string> = {
  pending: "Đang chờ",
  running: "Đang chạy",
  retry: "Chờ thử lại",
  completed: "Hoàn tất",
  failed: "Thất bại",
};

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


## s_c5828fa3667c49af — L01

**Câu hỏi:** Where is the HMAC-SHA256 hashing of opaque tokens with a server-side pepper implemented?

**Ý gold (1):**

1. core/security.py hash_token: hmac.new(pepper, raw_token, sha256).hexdigest().

**Ngữ cảnh:**

````text
# src/gps_density/core/security.py L62-67
def hash_token(raw_token: str, pepper: str) -> str:
    return hmac.new(
        pepper.encode("utf-8"),
        raw_token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

---

# src/gps_density/core/security.py L58-59
def generate_opaque_token() -> str:
    return secrets.token_urlsafe(32)

---

# src/gps_density/auth/service.py L181-182
    def _token_hash(self, raw_token: str) -> str:
        return hash_token(raw_token, self._settings.token_pepper)

---

# src/gps_density/auth/rate_limit.py L22-24
    def identity_hash(self, ip_address: str | None) -> str:
        identity = ip_address.strip() if ip_address else "unknown"
        return hash_token(f"login-ip:{identity}", self._settings.token_pepper)

---

# src/gps_density/operations/command_repository.py L148-157
def canonical_request_hash(action: str, payload: Mapping[str, object]) -> str:
    canonical = json.dumps(
        {"action": action, "payload": payload},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
        default=_json_default,
    )
    return sha256(canonical.encode("utf-8")).hexdigest()

---

# src/gps_density/core/security.py L46-48
def hash_password(value: str) -> str:
    validate_password(value)
    return _PASSWORD_HASHER.hash(value)

---

# src/gps_density/operations/provider.py L158-160
def _slot_lock_key(slot: int) -> int:
    digest = hashlib.sha256(f"haft:eupfin-provider:{slot}".encode()).digest()
    return int.from_bytes(digest[:8], byteorder="big", signed=True)

---

# src/gps_density/core/security.py L51-55
def verify_password(value: str, encoded: str) -> bool:
    try:
        return _PASSWORD_HASHER.verify(encoded, value)
    except (InvalidHashError, VerificationError):
        return False

---

# src/gps_density/operations/router.py L318-334
def _idempotency_key(
    value: Annotated[
        str,
        Header(
            alias="Idempotency-Key",
            min_length=8,
            max_length=128,
        ),
    ],
) -> str:
    if not value.isascii():
        raise ApiError(
            422,
            "OPERATIONS_VALIDATION_FAILED",
            "Idempotency-Key phải gồm 8-128 ký tự ASCII.",
        )
    return value

---

# src/gps_density/auth/service.py L36-41
class TokenPair:
    access_token: str
    refresh_token: str
    access_expires_at: datetime
    refresh_expires_at: datetime
    principal: Principal

---

# src/gps_density/mail/crypto.py L9-22
class OutboxPayloadCodec:
    def __init__(self, key: str) -> None:
        self._fernet = Fernet(key.encode("ascii"))

    def encrypt(self, payload: Mapping[str, object]) -> bytes:
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        return self._fernet.encrypt(raw.encode("utf-8"))

    def decrypt(self, ciphertext: bytes) -> dict[str, object]:
        raw = self._fernet.decrypt(ciphertext)
        value = json.loads(raw.decode("utf-8"))
        if not isinstance(value, dict):
            raise ValueError("Outbox payload must be an object")
        return value

---

# src/gps_density/auth/router.py L80-88
    def csrf_token(
        response: Response,
        token: str | None = Cookie(default=None, alias=CSRF_COOKIE),
    ) -> CsrfTokenResponse:
        if not token:
            token = generate_opaque_token()
            _set_csrf_cookie(response, token, settings)
        response.headers["Cache-Control"] = "no-store"
        return CsrfTokenResponse(csrf_token=token)

---

# src/gps_density/operations/command_service.py L454-461
def _idempotency_key_error(value: object) -> str | None:
    if (
        not isinstance(value, str)
        or not value.isascii()
        or not 8 <= len(value) <= 128
    ):
        return "Idempotency-Key phải gồm 8-128 ký tự ASCII."
    return None

---

# web/src/features/operations/operations-api.ts L203-205
function idempotencyHeaders(key: string): Record<string, string> {
  return { "Idempotency-Key": key };
}

---

# src/gps_density/auth/schemas.py L31-32
class CsrfTokenResponse(BaseModel):
    csrf_token: str

---

# src/gps_density/accounts/service.py L37-50
    def __init__(
        self,
        repository: AccountRepository,
        *,
        token_pepper: str,
        activation_ttl_hours: int,
        codec: OutboxPayloadCodec,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._token_pepper = token_pepper
        self._activation_ttl_hours = activation_ttl_hours
        self._codec = codec
        self._now = now or (lambda: datetime.now(timezone.utc))

---

# src/gps_density/operations/repository.py L161-170
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        *,
        secret_values: Sequence[str] = (),
    ) -> None:
        self._session_factory = session_factory
        self._secret_values = tuple(
            sorted({value for value in secret_values if value}, key=len, reverse=True)
        )

---

# src/gps_density/auth/rate_limit.py L130-134
    def _lock_identity(session: Session, identity_hash: str) -> None:
        session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:identity_hash, 0))"),
            {"identity_hash": identity_hash},
        )

---

# web/src/lib/api-client.ts L32-35
type CsrfTokenPayload = {
  csrf_token?: unknown;
};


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

# src/gps_density/eupfin/repository.py L55-64
    def __init__(
        self,
        session_factory: sessionmaker[Session],
        *,
        secret_values: Sequence[str] = (),
    ) -> None:
        self._session_factory = session_factory
        self._secret_values = tuple(
            sorted({value for value in secret_values if value}, key=len, reverse=True)
        )

---

# src/gps_density/accounts/schemas.py L62-63
class ActivateAccountRequest(BaseModel):
    token: str = Field(min_length=1, max_length=512)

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

# src/gps_density/accounts/service.py L124-133
    def activate(self, *, raw_token: str) -> None:
        if not raw_token:
            raise AccountFailure(
                "ACCOUNT_ACTIVATION_INVALID",
                "Liên kết kích hoạt không hợp lệ hoặc đã hết hạn.",
            )
        self._repository.activate_by_token(
            token_hash=hash_token(raw_token, self._token_pepper),
            now=self._now(),
        )

---

# web/src/lib/api-client.ts L177-213
async function fetchCsrfToken(): Promise<string> {
  let response: Response;
  try {
    response = await fetch(buildApiUrl(CSRF_PATH), {
      method: "GET",
      headers: { Accept: "application/json" },
      credentials: "include",
    });
  } catch {
    throw new ApiClientError(
      0,
      "NETWORK_ERROR",
      "Không thể kết nối tới máy chủ.",
    );
  }
  if (!response.ok) {
    throw await toApiError(response);
  }
  if (!isJsonResponse(response)) {
    throw new ApiClientError(
      response.status,
      "API_RESPONSE_INVALID",
      "Máy chủ trả dữ liệu không hợp lệ.",
    );
  }

  const payload = (await response.json()) as CsrfTokenPayload;
  if (typeof payload.csrf_token !== "string" || !payload.csrf_token) {
    throw new ApiClientError(
      response.status,
      "API_RESPONSE_INVALID",
      "Máy chủ trả dữ liệu không hợp lệ.",
    );
  }
  return payload.csrf_token;
}


---

# web/src/lib/api-client.ts L156-172
export function ensureCsrfToken(): Promise<string> {
  if (csrfToken) {
    return Promise.resolve(csrfToken);
  }
  if (!csrfInFlight) {
    csrfInFlight = fetchCsrfToken()
      .then((token) => {
        csrfToken = token;
        return token;
      })
      .finally(() => {
        csrfInFlight = null;
      });
  }
  return csrfInFlight;
}


---

# src/gps_density/auth/service.py L20-22
class ClientContext:
    ip_address: str | None
    user_agent: str | None
````


## s_ad5a9b8d1256d652 — I15

**Câu hỏi:** If RoleService._unique_permission_keys changes how it dedupes permission keys, which two service methods are affected?

**Ý gold (1):**

1. RoleService.create_role and RoleService.update_role, both of which call it to clean the incoming permission_keys tuple before passing it to the repository.

**Ngữ cảnh:**

````text
# src/gps_density/roles/service.py L116-117
    def _unique_permission_keys(values: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(dict.fromkeys(value.strip() for value in values if value.strip()))

---

# src/gps_density/roles/repository.py L336-357
    def _replace_permissions(
        session: Session,
        role_id: UUID,
        permission_keys: tuple[str, ...],
        *,
        actor_id: UUID,
        now: datetime,
    ) -> None:
        session.execute(
            delete(RolePermission).where(RolePermission.role_id == role_id)
        )
        session.add_all(
            [
                RolePermission(
                    role_id=role_id,
                    permission_key=key,
                    assigned_by_id=actor_id,
                    assigned_at=now,
                )
                for key in permission_keys
            ]
        )

---

# src/gps_density/roles/repository.py L323-333
    def _require_permissions(
        session: Session,
        permission_keys: tuple[str, ...],
    ) -> None:
        existing = set(
            session.scalars(
                select(Permission.key).where(Permission.key.in_(permission_keys))
            ).all()
        )
        if existing != set(permission_keys):
            raise RoleValidationError("ROLE_PERMISSION_NOT_FOUND")

---

# src/gps_density/roles/schemas.py L34-35
class RoleDetailResponse(RoleSummaryResponse):
    permission_keys: tuple[str, ...]

---

# web/src/features/admin/admin-types.ts L66-69
export type RoleDetail = RoleSummary & {
  permission_keys: string[];
};


---

# src/gps_density/roles/service.py L12-91
class RoleService:
    def __init__(
        self,
        repository: RoleRepository,
        *,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._now = now or (lambda: datetime.now(timezone.utc))

    def list_roles(self) -> tuple[RoleSummary, ...]:
        return self._repository.list_roles()

    def get_role(self, role_id: UUID) -> RoleDetail | None:
        return self._repository.get_role(role_id)

    def list_permissions(self) -> tuple[PermissionView, ...]:
        return self._repository.list_permissions()

    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        return self._repository.list_audit_events(
            actor_user_id=actor_user_id,
            action=action,
            from_at=from_at,
            to_at=to_at,
            page=page,
            page_size=page_size,
        )

    def create_role(
        self,
        *,
        actor_id: UUID,
        name: str,
        description: str,
        permission_keys: tuple[str, ...],
    ) -> RoleDetail:
        clean_name, normalized_name, clean_description = self._validated_text(
            name, description
        )
        keys = self._unique_permission_keys(permission_keys)
        return self._repository.create_role(
            actor_id=actor_id,
            name=clean_name,
            normalized_name=normalized_name,
            description=clean_description,
            permission_keys=keys,
            now=self._now(),
        )

    def update_role(
        self,
        *,
        actor_id: UUID,
        role_id: UUID,
        name: str,
        description: str,
        permission_keys: tuple[str, ...],
        expected_version: int,
    ) -> RoleDetail:
        if expected_version < 1:
            raise RoleValidationError("ROLE_VERSION_INVALID")
        clean_name, normalized_name, clean_description = self._validated_text(
            name, description
        )
        keys = self._unique_permission_keys(permission_keys)
        return self._repository.update_role(
            actor_id=actor_id,
            role_id=role_id,
            name=clean_name,
            normalized_name=normalized_name,

---

# src/gps_density/roles/service.py L71-96
    def update_role(
        self,
        *,
        actor_id: UUID,
        role_id: UUID,
        name: str,
        description: str,
        permission_keys: tuple[str, ...],
        expected_version: int,
    ) -> RoleDetail:
        if expected_version < 1:
            raise RoleValidationError("ROLE_VERSION_INVALID")
        clean_name, normalized_name, clean_description = self._validated_text(
            name, description
        )
        keys = self._unique_permission_keys(permission_keys)
        return self._repository.update_role(
            actor_id=actor_id,
            role_id=role_id,
            name=clean_name,
            normalized_name=normalized_name,
            description=clean_description,
            permission_keys=keys,
            expected_version=expected_version,
            now=self._now(),
        )

---

# web/src/features/admin/admin-types.ts L88-93
export type RoleInput = {
  name: string;
  description: string;
  permission_keys: string[];
};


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

# src/gps_density/iam/permissions.py L192-193
def permission_keys() -> tuple[str, ...]:
    return tuple(item.key for item in PERMISSIONS)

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

# src/gps_density/roles/schemas.py L43-46
class CreateRoleRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=2_000)
    permission_keys: tuple[str, ...] = Field(default=(), max_length=100)

---

# src/gps_density/roles/router.py L94-111
    def update_role(
        role_id: UUID,
        payload: UpdateRoleRequest,
        principal: Annotated[
            Principal, Depends(require_permission("roles.update"))
        ],
    ) -> RoleDetailResponse:
        role = _run_role_operation(
            lambda: role_service.update_role(
                actor_id=principal.user_id,
                role_id=role_id,
                name=payload.name,
                description=payload.description,
                permission_keys=payload.permission_keys,
                expected_version=payload.version,
            )
        )
        return _detail_response(role)

---

# src/gps_density/roles/repository.py L37-42
class PermissionView:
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

# src/gps_density/roles/repository.py L59-60
class RoleDetail(RoleSummary):
    permissions: tuple[PermissionView, ...]

---

# src/gps_density/roles/schemas.py L9-14
class PermissionResponse(BaseModel):
    key: str
    title_vi: str
    description_vi: str
    module: str
    sort_order: int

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

# src/gps_density/iam/permissions.py L5-10
class PermissionDefinition:
    key: str
    title_vi: str
    description_vi: str
    module: str
    sort_order: int

---

# src/gps_density/roles/repository.py L28-29
class RoleConflict(RoleDomainError):
    """Raised when current role state rejects a mutation."""

---

# src/gps_density/operations/command_service.py L454-461
def _idempotency_key_error(value: object) -> str | None:
    if (
        not isinstance(value, str)
        or not value.isascii()
        or not 8 <= len(value) <= 128
    ):
        return "Idempotency-Key phải gồm 8-128 ký tự ASCII."
    return None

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

# web/src/features/admin/admin-types.ts L75-82
export type Permission = {
  key: string;
  title_vi: string;
  description_vi: string;
  module: string;
  sort_order: number;
};

````


## s_aa2c4f40bcf87fc0 — H14

**Câu hỏi:** What happens to nested dict or list values inside an audit log entry when it's sanitized for storage?

**Ý gold (2):**

1. sanitize_audit_value keeps None/bool/int/float as-is, truncates strings to 2000 characters, turns lists/tuples into lists of recursively sanitized items, and sends any Mapping to sanitize_audit_changes, which rebuilds the dict dropping every key matching password|token|secret|cookie|connection (case-insensitive) and sanitizing the remaining values recursively.
2. Any other object becomes {'type': <class name>}.

**Ngữ cảnh:**

````text
# src/gps_density/iam/audit.py L23-32
def sanitize_audit_value(value: object) -> object:
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return value[:2_000]
    if isinstance(value, Mapping):
        return sanitize_audit_changes(value)
    if isinstance(value, (list, tuple)):
        return [sanitize_audit_value(item) for item in value]
    return {"type": type(value).__name__}

---

# src/gps_density/iam/audit.py L13-20
def sanitize_audit_changes(
    value: Mapping[str, object],
) -> dict[str, object]:
    return {
        key: sanitize_audit_value(item)
        for key, item in value.items()
        if not SENSITIVE_AUDIT_KEYS.search(key)
    }

---

# src/gps_density/operations/repository.py L2571-2575
    def sanitize_error(self, error: str) -> str:
        sanitized = str(error)
        for secret in self._secret_values:
            sanitized = sanitized.replace(secret, "[REDACTED]")
        return sanitized[:2000]

---

# src/gps_density/operations/command_repository.py L131-135
class AuditChange:
    entity_type: str
    entity_id: str | None
    before: Mapping[str, object]
    after: Mapping[str, object]

---

# src/gps_density/operations/command_repository.py L996-1022
    def _write_audit(
        self,
        session: Session,
        *,
        actor: OperationActor,
        request_id: str,
        action: str,
        change: AuditChange,
    ) -> None:
        payload = sanitize_audit_changes(
            {
                "actor_id": str(actor.account_id),
                "request_id": request_id,
                "before": _json_safe_mapping(change.before),
                "after": _json_safe_mapping(change.after),
            }
        )
        session.add(
            OperationsAuditLog(
                action=action,
                entity_type=change.entity_type,
                entity_id=change.entity_id,
                actor=actor.email,
                payload=payload,
                created_at=self._clock(),
            )
        )

---

# src/gps_density/eupfin/repository.py L738-742
    def sanitize_error(self, error: str) -> str:
        sanitized = str(error)
        for secret in self._secret_values:
            sanitized = sanitized.replace(secret, "[REDACTED]")
        return sanitized[:2000]

---

# src/gps_density/accounts/repository.py L714-735
    def _add_audit(
        session: Session,
        *,
        actor_id: UUID | None,
        action: str,
        user_id: UUID,
        changes: dict[str, object],
        now: datetime,
    ) -> None:
        session.add(
            SecurityAuditEvent(
                actor_user_id=actor_id,
                action=action,
                target_type="user",
                target_id=str(user_id),
                result="success",
                request_id=None,
                ip_address=None,
                changes_json=sanitize_audit_changes(changes),
                created_at=now,
            )
        )

---

# src/gps_density/roles/router.py L202-214
def _audit_response(event: AuditEventView) -> AuditEventResponse:
    return AuditEventResponse(
        id=event.id,
        actor_user_id=event.actor_user_id,
        action=event.action,
        target_type=event.target_type,
        target_id=event.target_id,
        result=event.result,
        request_id=event.request_id,
        ip_address=event.ip_address,
        changes=event.changes,
        created_at=event.created_at,
    )

---

# src/gps_density/operations/models.py L421-433
class OperationsAuditLog(Base):
    __tablename__ = "operations_audit_log"
    __table_args__ = (
        Index("ix_operations_audit_created", "created_at", "id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    entity_type: Mapped[str] = mapped_column(Text, nullable=False)
    entity_id: Mapped[str | None] = mapped_column(Text)
    actor: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

---

# src/gps_density/operations/command_repository.py L1116-1123
def _run_audit_snapshot(run: BackfillRun) -> dict[str, object]:
    return {
        "status": run.status.value,
        "failed_job_count": run.failed_job_count,
        "finished_at": _json_safe(run.finished_at),
        "cancel_requested_at": _json_safe(run.cancel_requested_at),
        "cancel_requested_by": run.cancel_requested_by,
    }

---

# src/gps_density/roles/schemas.py L66-70
class AuditEventListResponse(BaseModel):
    items: tuple[AuditEventResponse, ...]
    total: int
    page: int
    page_size: int

---

# src/gps_density/roles/repository.py L64-74
class AuditEventView:
    id: int
    actor_user_id: UUID | None
    action: str
    target_type: str
    target_id: str
    result: str
    request_id: str | None
    ip_address: str | None
    changes: dict[str, object]
    created_at: datetime

---

# src/gps_density/operations/command_repository.py L1130-1143
def _json_safe(value: object) -> object:
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, (date, datetime, time)):
        return value.isoformat()
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, Mapping):
        return _json_safe_mapping(value)
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return {"type": type(value).__name__}

---

# src/gps_density/roles/repository.py L360-381
    def _add_audit(
        session: Session,
        *,
        actor_id: UUID,
        action: str,
        role_id: UUID,
        changes: dict[str, object],
        now: datetime,
    ) -> None:
        session.add(
            SecurityAuditEvent(
                actor_user_id=actor_id,
                action=action,
                target_type="role",
                target_id=str(role_id),
                result="success",
                request_id=None,
                ip_address=None,
                changes_json=sanitize_audit_changes(changes),
                created_at=now,
            )
        )

---

# src/gps_density/operations/repository.py L86-88
class OperationsCleanupResult:
    deleted_audit_count: int
    deleted_idempotency_count: int

---

# src/gps_density/roles/router.py L150-176
    def list_audit_events(
        principal: Annotated[
            Principal, Depends(require_permission("audit.view"))
        ],
        actor_user_id: UUID | None = None,
        action: str | None = Query(default=None, max_length=100),
        from_at: datetime | None = Query(default=None, alias="from"),
        to_at: datetime | None = Query(default=None, alias="to"),
        page: int = Query(default=1, ge=1),
        page_size: int = Query(default=20, ge=1, le=100),
    ) -> AuditEventListResponse:
        result = _run_role_operation(
            lambda: role_service.list_audit_events(
                actor_user_id=actor_user_id,
                action=action,
                from_at=from_at,
                to_at=to_at,
                page=page,
                page_size=page_size,
            )
        )
        return AuditEventListResponse(
            items=tuple(_audit_response(item) for item in result.items),
            total=result.total,
            page=result.page,
            page_size=result.page_size,
        )

---

# src/gps_density/operations/command_repository.py L1126-1127
def _json_safe_mapping(value: Mapping[str, object]) -> dict[str, object]:
    return {key: _json_safe(item) for key, item in value.items()}

---

# src/gps_density/roles/repository.py L122-176
    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        if page < 1 or not 1 <= page_size <= 100:
            raise RoleValidationError("AUDIT_PAGINATION_INVALID")
        conditions = []
        if actor_user_id is not None:
            conditions.append(
                SecurityAuditEvent.actor_user_id == actor_user_id
            )
        if action:
            conditions.append(SecurityAuditEvent.action == action.strip())
        if from_at is not None:
            conditions.append(SecurityAuditEvent.created_at >= from_at)
        if to_at is not None:
            conditions.append(SecurityAuditEvent.created_at <= to_at)
        with self._session_factory() as session:
            total = session.scalar(
                select(func.count())
                .select_from(SecurityAuditEvent)
                .where(*conditions)
            )
            rows = session.scalars(
                select(SecurityAuditEvent)
                .where(*conditions)
                .order_by(
                    SecurityAuditEvent.created_at.desc(),
                    SecurityAuditEvent.id.desc(),
                )
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
            items = tuple(
                AuditEventView(
                    id=row.id,
                    actor_user_id=row.actor_user_id,
                    action=row.action,
                    target_type=row.target_type,
                    target_id=row.target_id,
                    result=row.result,
                    request_id=row.request_id,
                    ip_address=row.ip_address,
                    changes=dict(row.changes_json),
                    created_at=row.created_at,
                )
                for row in rows
            )
        return Page(items, int(total or 0), page, page_size)

---

# src/gps_density/roles/schemas.py L53-63
class AuditEventResponse(BaseModel):
    id: int
    actor_user_id: UUID | None
    action: str
    target_type: str
    target_id: str
    result: str
    request_id: str | None
    ip_address: str | None
    changes: dict[str, object]
    created_at: datetime

---

# src/gps_density/roles/service.py L31-48
    def list_audit_events(
        self,
        *,
        actor_user_id: UUID | None,
        action: str | None,
        from_at: datetime | None,
        to_at: datetime | None,
        page: int,
        page_size: int,
    ) -> Page[AuditEventView]:
        return self._repository.list_audit_events(
            actor_user_id=actor_user_id,
            action=action,
            from_at=from_at,
            to_at=to_at,
            page=page,
            page_size=page_size,
        )

---

# src/gps_density/iam/models.py L144-162
class SecurityAuditEvent(Base):
    __tablename__ = "security_audit_events"
    __table_args__ = (
        Index("ix_security_audit_events_created", "created_at", "id"),
        Index("ix_security_audit_events_actor", "actor_user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    actor_user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    target_type: Mapped[str] = mapped_column(String(100), nullable=False)
    target_id: Mapped[str] = mapped_column(String(100), nullable=False)
    result: Mapped[str] = mapped_column(String(50), nullable=False)
    request_id: Mapped[str | None] = mapped_column(String(100))
    ip_address: Mapped[str | None] = mapped_column(String(45))
    changes_json: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
````


## s_c642eb6f00d5f3e0 — H03

**Câu hỏi:** How does the GPS provider client classify HTTP and API errors into retryable, fatal and job-level errors?

**Ý gold (4):**

1. Network errors, HTTP 429 and 5xx -> RetryableEupfinError (with Retry-After)
2. 401/403 -> FatalEupfinError
3. other non-2xx or malformed payload -> JobEupfinError
4. API status 4 -> fatal, status 2 -> retryable, other non-1 -> job error.

**Ngữ cảnh:**

````text
# src/gps_density/eupfin/api.py L43-44
class JobEupfinError(EupfinError):
    """A non-retryable failure limited to one ingestion job."""

---

# src/gps_density/eupfin/api.py L24-36
class RetryableEupfinError(EupfinError):
    """A transient failure that may succeed on a later attempt."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        retry_after_seconds: float | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.retry_after_seconds = retry_after_seconds

---

# src/gps_density/eupfin/api.py L140-145
    def _raise_api_status(endpoint: str, status: int) -> NoReturn:
        if status == 4:
            raise FatalEupfinError(f"Eupfin status {status} from {endpoint}")
        if status == 2:
            raise RetryableEupfinError(f"Eupfin status {status} from {endpoint}")
        raise JobEupfinError(f"Eupfin status {status} from {endpoint}")

---

# web/src/features/operations/status/map-refresh-modal.tsx L24-34
function apiErrorMessage(error: unknown): string {
  if (!(error instanceof ApiClientError)) {
    return "Không thể gửi yêu cầu. Vui lòng thử lại.";
  }
  const prefix = error.status === 409 ? "Xung đột: " : "";
  const requestId = error.status === 503 && error.requestId
    ? ` Mã yêu cầu: ${error.requestId}.`
    : "";
  return `${prefix}${error.message}${requestId}`;
}


---

# src/gps_density/api/errors.py L11-23
class ApiError(RuntimeError):
    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: Mapping[str, object] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = dict(details) if details is not None else None

---

# src/gps_density/api/errors.py L44-55
    async def api_error_handler(
        request: Request, error: ApiError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=error.status_code,
            content=error_body(
                error.code,
                error.message,
                _request_id(request),
                error.details,
            ),
        )

---

# src/gps_density/eupfin/api.py L39-40
class FatalEupfinError(EupfinError):
    """A configuration or account failure that should stop the run."""

---

# web/src/features/dashboard/dashboard-types.ts L2-3
export type AttentionReason = "retry" | "without_gps" | "stale" | "due";


---

# src/gps_density/operations/map_worker.py L41-49
    def retry_map_refresh(
        self,
        queue_id: int,
        worker_instance_id: str,
        error: str,
        *,
        now: datetime,
        next_retry_at: datetime,
    ) -> None: ...

---

# src/gps_density/api/app.py L98-114
    async def unexpected_error(
        request: Request,
        error: Exception,
    ) -> JSONResponse:
        request_id = str(getattr(request.state, "request_id", uuid4()))
        LOGGER.error(
            "Unexpected API error type=%s request_id=%s",
            type(error).__name__,
            request_id,
        )
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Unexpected server error",
                "request_id": request_id,
            },
        )

---

# src/gps_density/eupfin/types.py L8-14
class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    RETRY = "retry"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

---

# src/gps_density/map_api/filters.py L8-9
class MapFilterError(ValueError):
    """Raised when an API filter cannot be safely queried."""

---

# src/gps_density/eupfin/api.py L20-21
class EupfinError(RuntimeError):
    """Base class for sanitized Eupfin request errors."""

---

# src/gps_density/map_api/builder.py L67-73
    def fail(
        self,
        build_id: int,
        sanitized_error: str,
        *,
        finished_at: datetime,
    ) -> None: ...

---

# src/gps_density/operations/provider.py L15-16
class ProviderCircuitOpenError(RuntimeError):
    """Raised before HTTP when the shared provider circuit is open."""

---

# src/gps_density/operations/backfill_worker.py L270-281
    def _failed_result(
        job_id: int,
        error: BaseException,
    ) -> ReconciliationWorkerResult:
        return ReconciliationWorkerResult(
            claimed=True,
            completed=False,
            job_id=job_id,
            points_received=0,
            points_changed=0,
            error=str(error),
        )

---

# src/gps_density/operations/types.py L41-44
class MapRefreshStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    RETRY = "retry"

---

# web/src/lib/api-client.ts L42-61
  constructor(
    status: number,
    code: string,
    message: string,
    requestId: string | null = null,
    details: Record<string, unknown> | null = null,
  ) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
    this.details = details;
  }
}

let refreshInFlight: Promise<boolean> | null = null;
let csrfToken: string | null = null;
let csrfInFlight: Promise<string> | null = null;


---

# web/src/lib/api-client.ts L214-245
async function toApiError(response: Response): Promise<ApiClientError> {
  if (isJsonResponse(response)) {
    try {
      const payload = (await response.json()) as ApiErrorPayload;
      const code = payload.error?.code;
      const message = payload.error?.message;
      const requestId = payload.error?.request_id;
      const details = payload.error?.details;

      if (typeof code === "string" && typeof message === "string") {
        return new ApiClientError(
          response.status,
          code,
          message,
          typeof requestId === "string" ? requestId : null,
          details !== null && typeof details === "object" && !Array.isArray(details)
            ? details as Record<string, unknown>
            : null,
        );
      }
    } catch {
      // Fall through to the safe generic error below.
    }
  }

  return new ApiClientError(
    response.status,
    "API_REQUEST_FAILED",
    "Yêu cầu không thể hoàn tất.",
  );
}


---

# src/gps_density/map_api/builder.py L43-43
    def requeue_failed(self, from_date: date, to_date: date) -> int: ...

---

# src/gps_density/mail/service.py L151-169
    def _retry_or_fail(
        self,
        claim: EmailOutboxRecord,
        error_code: str,
    ) -> EmailOutboxStatus:
        if claim.attempt_count >= self._max_attempts:
            self._mark_failed(claim, error_code)
            return EmailOutboxStatus.FAILED
        now = self._now()
        self._repository.mark_retry(
            claim.id,
            worker_id=self._worker_id,
            now=now,
            next_attempt_at=now
            + timedelta(seconds=self._backoff_seconds(claim.attempt_count)),
            error_code=error_code,
            error_message=_safe_error_message(error_code),
        )
        return EmailOutboxStatus.RETRY

---

# src/gps_density/operations/live_worker.py L231-245
    def _retry_claim(
        self,
        vehicle_id: int,
        attempt_number: int,
        error: str,
    ) -> None:
        now = self._now()
        delay = max(0.0, self._backoff_seconds(attempt_number))
        self._repository.retry_live_vehicle(
            vehicle_id,
            self._instance_id,
            error,
            now=now,
            next_retry_at=now + timedelta(seconds=delay),
        )

---

# src/gps_density/api/app.py L76-80
    async def map_filter_error(
        request: Request,
        error: MapFilterError,
    ) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": str(error)})

---

# web/src/features/operations/runs/run-form-modal.tsx L48-58
function apiErrorMessage(error: unknown): string {
  if (!(error instanceof ApiClientError)) {
    return "Không thể tạo lần chạy. Vui lòng thử lại.";
  }
  const prefix = error.status === 409 ? "Xung đột: " : "";
  const requestId = error.status === 503 && error.requestId
    ? ` Mã yêu cầu: ${error.requestId}.`
    : "";
  return `${prefix}${error.message}${requestId}`;
}


---

# web/src/features/admin/roles/use-roles.ts L15-20
function normalizeError(error: unknown): ApiClientError {
  return error instanceof ApiClientError
    ? error
    : new ApiClientError(0, "NETWORK_ERROR", "Không thể kết nối tới máy chủ.");
}


---

# web/src/features/dashboard/use-dashboard.ts L29-34
function normalizeError(error: unknown): ApiClientError {
  return error instanceof ApiClientError
    ? error
    : new ApiClientError(0, "NETWORK_ERROR", "Không thể kết nối tới máy chủ.");
}


---

# src/gps_density/mail/provider.py L31-37
class RetryableMailError(MailDeliveryError):
    def __init__(
        self,
        code: str = "SMTP_TEMPORARY",
        message: str = "SMTP tạm thời không khả dụng.",
    ) -> None:
        super().__init__(code, message)

---

# src/gps_density/operations/repository.py L1954-1981
    def retry_map_refresh(
        self,
        queue_id: int,
        worker_instance_id: str,
        error: str,
        *,
        now: datetime,
        next_retry_at: datetime,
    ) -> None:
        with self._session_factory.begin() as session:
            queue = self._owned_map_refresh(
                session,
                queue_id,
                worker_instance_id,
            )
            queue.status = MapRefreshStatus.RETRY
            queue.next_retry_at = next_retry_at
            queue.lease_expires_at = None
            queue.worker_instance_id = None
            queue.last_error = self.sanitize_error(error)
            queue.updated_at = now
            self._clear_worker_vehicle(
                session,
                worker_instance_id,
                queue.vehicle_id,
                now,
                processed=False,
            )

---

# src/gps_density/eupfin/repository.py L442-451
    def schedule_retry(
        self, job_id: int, error: str, next_retry_at: datetime
    ) -> None:
        with self._session_factory.begin() as session:
            job = self._running_job(session, job_id)
            job.status = JobStatus.RETRY
            job.last_error = self.sanitize_error(error)
            job.next_retry_at = next_retry_at
            job.lease_expires_at = None
            job.updated_at = datetime.now(timezone.utc)

---

# web/src/lib/api-client.ts L23-31
type ApiErrorPayload = {
  error?: {
    code?: unknown;
    message?: unknown;
    request_id?: unknown;
    details?: unknown;
  };
};


---

# web/src/features/operations/use-operations-polling.ts L25-36
function normalizeError(error: unknown): ApiClientError {
  if (error instanceof ApiClientError) {
    return error;
  }

  return new ApiClientError(
    0,
    "OPERATIONS_POLLING_FAILED",
    error instanceof Error ? error.message : "Không thể tải dữ liệu vận hành.",
  );
}


---

# src/gps_density/operations/fleet_sync.py L146-162
    def _apply_rate_limit_cooldown(
        self,
        error: RetryableEupfinError,
    ) -> None:
        if error.status_code != 429:
            return
        now = self._now()
        delay = (
            60.0
            if error.retry_after_seconds is None
            else max(0.0, error.retry_after_seconds)
        )
        self._repository.apply_provider_cooldown(
            now + timedelta(seconds=delay),
            str(error),
            now,
        )

---

# web/src/features/operations/operations-types.ts L17-23
export type JobStatus =
  | "pending"
  | "running"
  | "retry"
  | "completed"
  | "failed"
  | "cancelled";

---

# src/gps_density/operations/types.py L6-11
class FleetSyncRequestStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    RETRY = "retry"
    COMPLETED = "completed"
    FAILED = "failed"
````
