import {
  AlertCircle,
  CheckCircle2,
  Copy,
  KeyRound,
  Loader2,
  LogOut,
  Phone,
  Power,
  PowerOff,
  RefreshCw,
  RotateCw,
  Settings,
  Shuffle,
  Upload,
} from "lucide-react";
import { FormEvent, useEffect, useMemo, useState } from "react";
import { api } from "./api";
import type { ImportResult, PhoneCode, RandomPhone } from "./types";

type Tab = "codes" | "random" | "manage";
type Toast = { id: number; message: string; tone: "success" | "error" };

const sampleImport = "13185167992----https://fucheng.dpdns.org/newApi/iuLyLqjs";

function formatTime(value?: string | null) {
  if (!value) return "未刷新";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString("zh-CN", { hour12: false });
}

function statusLabel(status: PhoneCode["status"]) {
  return status === "available" ? "可用" : "不可用";
}

export function App() {
  const [authenticated, setAuthenticated] = useState<boolean | null>(null);
  const [tab, setTab] = useState<Tab>("codes");
  const [codes, setCodes] = useState<PhoneCode[]>([]);
  const [phones, setPhones] = useState<PhoneCode[]>([]);
  const [randomPhone, setRandomPhone] = useState<RandomPhone | null>(null);
  const [loading, setLoading] = useState(false);
  const [toast, setToast] = useState<Toast | null>(null);

  const showToast = (message: string, tone: Toast["tone"] = "success") => {
    const nextToast = { id: Date.now(), message, tone };
    setToast(nextToast);
    window.setTimeout(() => {
      setToast((current) => (current?.id === nextToast.id ? null : current));
    }, 2600);
  };

  const handleAuthError = (error: unknown) => {
    const message = error instanceof Error ? error.message : "请求失败";
    if (message === "请先登录") {
      setAuthenticated(false);
    }
    showToast(message, "error");
  };

  const loadCodes = async () => {
    try {
      const payload = await api.codes();
      setCodes(payload.items);
    } catch (error) {
      handleAuthError(error);
    }
  };

  const loadPhones = async () => {
    try {
      const payload = await api.phones();
      setPhones(payload.items);
    } catch (error) {
      handleAuthError(error);
    }
  };

  const loadRandomPhone = async () => {
    setLoading(true);
    try {
      setRandomPhone(await api.randomPhone());
    } catch (error) {
      setRandomPhone(null);
      handleAuthError(error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    api
      .session()
      .then(() => setAuthenticated(true))
      .catch(() => setAuthenticated(false));
  }, []);

  useEffect(() => {
    if (!authenticated) return;
    loadCodes();
    loadPhones();
    loadRandomPhone();
    const timer = window.setInterval(loadCodes, 5000);
    return () => window.clearInterval(timer);
  }, [authenticated]);

  const copyText = async (text: string, label: string) => {
    await navigator.clipboard.writeText(text);
    showToast(`${label}已复制`);
  };

  if (authenticated === null) {
    return <LoadingScreen />;
  }

  if (!authenticated) {
    return (
      <>
        <LoginScreen
          onLogin={() => {
            setAuthenticated(true);
            showToast("登录成功");
          }}
          onError={(message) => showToast(message, "error")}
        />
        <ToastView toast={toast} />
      </>
    );
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">
            <Phone size={22} />
          </div>
          <div>
            <h1>接码管理</h1>
            <p>{codes.length} 个号码 · {codes.filter((item) => item.latestCode).length} 条验证码</p>
          </div>
        </div>
        <button
          className="icon-button"
          type="button"
          title="退出登录"
          onClick={async () => {
            await api.logout();
            setAuthenticated(false);
          }}
        >
          <LogOut size={18} />
        </button>
      </header>

      <nav className="tabs" aria-label="主导航">
        <TabButton active={tab === "codes"} icon={<KeyRound size={17} />} onClick={() => setTab("codes")}>
          验证码
        </TabButton>
        <TabButton active={tab === "random"} icon={<Shuffle size={17} />} onClick={() => setTab("random")}>
          随机号码
        </TabButton>
        <TabButton active={tab === "manage"} icon={<Settings size={17} />} onClick={() => setTab("manage")}>
          管理
        </TabButton>
      </nav>

      <main>
        {tab === "codes" && (
          <CodesPanel
            codes={codes}
            onRefresh={async (phoneId) => {
              setLoading(true);
              try {
                await api.refreshPhone(phoneId);
                await loadCodes();
                showToast("刷新完成");
              } catch (error) {
                handleAuthError(error);
              } finally {
                setLoading(false);
              }
            }}
            onCopy={copyText}
            loading={loading}
          />
        )}
        {tab === "random" && (
          <RandomPanel
            phone={randomPhone}
            loading={loading}
            onChange={loadRandomPhone}
            onCopy={copyText}
          />
        )}
        {tab === "manage" && (
          <ManagePanel
            phones={phones}
            onImported={async (result) => {
              await Promise.all([loadPhones(), loadCodes(), loadRandomPhone()]);
              showToast(`新增 ${result.imported} 个，更新 ${result.updated} 个`);
            }}
            onToggle={async (phone) => {
              await api.setAvailability(phone.id, phone.status !== "available");
              await Promise.all([loadPhones(), loadCodes(), loadRandomPhone()]);
            }}
            onError={(message) => showToast(message, "error")}
          />
        )}
      </main>
      <ToastView toast={toast} />
    </div>
  );
}

function LoadingScreen() {
  return (
    <div className="center-screen">
      <Loader2 className="spin" size={30} />
    </div>
  );
}

function LoginScreen({ onLogin, onError }: { onLogin: () => void; onError: (message: string) => void }) {
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setBusy(true);
    try {
      await api.login(password);
      onLogin();
    } catch (error) {
      onError(error instanceof Error ? error.message : "登录失败");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="login-screen">
      <form className="login-panel" onSubmit={submit}>
        <div className="brand-mark">
          <KeyRound size={24} />
        </div>
        <h1>接码管理</h1>
        <label>
          <span>访问密码</span>
          <input
            autoFocus
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            type="password"
            placeholder="APP_PASSWORD"
          />
        </label>
        <button className="primary-button" disabled={busy} type="submit">
          {busy ? <Loader2 className="spin" size={18} /> : <Power size={18} />}
          进入
        </button>
      </form>
    </div>
  );
}

function TabButton({
  active,
  icon,
  children,
  onClick,
}: {
  active: boolean;
  icon: React.ReactNode;
  children: React.ReactNode;
  onClick: () => void;
}) {
  return (
    <button className={`tab-button ${active ? "active" : ""}`} onClick={onClick} type="button">
      {icon}
      {children}
    </button>
  );
}

function CodesPanel({
  codes,
  onRefresh,
  onCopy,
  loading,
}: {
  codes: PhoneCode[];
  onRefresh: (phoneId: number) => Promise<void>;
  onCopy: (text: string, label: string) => Promise<void>;
  loading: boolean;
}) {
  if (!codes.length) {
    return (
      <section className="empty-state">
        <KeyRound size={32} />
        <h2>暂无手机号</h2>
      </section>
    );
  }

  return (
    <section className="code-grid">
      {codes.map((item) => (
        <article className="code-row" key={item.id}>
          <div className="row-main">
            <div className="phone-line">
              <span>{item.phoneNumber}</span>
              <StatusBadge status={item.status} />
            </div>
            <p>{item.rawText ?? item.lastError ?? "等待验证码"}</p>
            <div className="time-line">
              <span>{item.messageTime ?? formatTime(item.lastCheckedAt)}</span>
              {item.lastError && <span className="error-text">{item.lastError}</span>}
            </div>
          </div>
          <div className="row-actions">
            <button
              className="copy-code-button"
              disabled={!item.latestCode}
              onClick={() => item.latestCode && onCopy(item.latestCode, "验证码")}
              type="button"
            >
              <Copy size={18} />
              <span>{item.latestCode ?? "暂无验证码"}</span>
            </button>
            <button
              className="icon-button"
              disabled={loading}
              onClick={() => onRefresh(item.id)}
              title="手动刷新"
              type="button"
            >
              <RefreshCw size={18} className={loading ? "spin" : ""} />
            </button>
          </div>
        </article>
      ))}
    </section>
  );
}

function RandomPanel({
  phone,
  loading,
  onChange,
  onCopy,
}: {
  phone: RandomPhone | null;
  loading: boolean;
  onChange: () => Promise<void>;
  onCopy: (text: string, label: string) => Promise<void>;
}) {
  return (
    <section className="random-panel">
      <div className="random-number">{phone?.phoneNumber ?? "暂无可用号码"}</div>
      <div className="random-actions">
        <button
          className="primary-button large"
          disabled={!phone}
          onClick={() => phone && onCopy(phone.phoneNumber, "手机号")}
          type="button"
        >
          <Copy size={20} />
          复制
        </button>
        <button className="secondary-button large" disabled={loading} onClick={onChange} type="button">
          {loading ? <Loader2 className="spin" size={20} /> : <Shuffle size={20} />}
          换一个
        </button>
      </div>
    </section>
  );
}

function ManagePanel({
  phones,
  onImported,
  onToggle,
  onError,
}: {
  phones: PhoneCode[];
  onImported: (result: ImportResult) => Promise<void>;
  onToggle: (phone: PhoneCode) => Promise<void>;
  onError: (message: string) => void;
}) {
  const [text, setText] = useState(sampleImport);
  const [importResult, setImportResult] = useState<ImportResult | null>(null);
  const availableCount = useMemo(
    () => phones.filter((phone) => phone.status === "available").length,
    [phones],
  );

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    try {
      const result = await api.importPhones(text);
      setImportResult(result);
      await onImported(result);
    } catch (error) {
      onError(error instanceof Error ? error.message : "导入失败");
    }
  };

  return (
    <section className="manage-layout">
      <form className="import-panel" onSubmit={submit}>
        <div className="section-heading">
          <div>
            <h2>导入</h2>
            <p>{phones.length} 个号码 · {availableCount} 个可用</p>
          </div>
          <button className="primary-button" type="submit">
            <Upload size={18} />
            导入
          </button>
        </div>
        <textarea value={text} onChange={(event) => setText(event.target.value)} />
        {importResult && (
          <div className="import-result">
            <CheckCircle2 size={17} />
            新增 {importResult.imported} 个，更新 {importResult.updated} 个，跳过 {importResult.skipped.length} 行
          </div>
        )}
        {importResult?.skipped.map((row) => (
          <div className="skip-row" key={`${row.lineNumber}-${row.reason}`}>
            第 {row.lineNumber} 行：{row.reason}
          </div>
        ))}
      </form>

      <div className="phone-list">
        {phones.map((phone) => (
          <article className="phone-item" key={phone.id}>
            <div>
              <div className="phone-line">
                <span>{phone.phoneNumber}</span>
                <StatusBadge status={phone.status} />
              </div>
              <p>{phone.codeUrl}</p>
              <small>{phone.latestCode ? `最近验证码：${phone.latestCode}` : "暂无验证码"}</small>
            </div>
            <button
              className={phone.status === "available" ? "danger-button" : "secondary-button"}
              onClick={() => onToggle(phone)}
              type="button"
            >
              {phone.status === "available" ? <PowerOff size={17} /> : <Power size={17} />}
              {phone.status === "available" ? "设为不可用" : "设为可用"}
            </button>
          </article>
        ))}
      </div>
    </section>
  );
}

function StatusBadge({ status }: { status: PhoneCode["status"] }) {
  return (
    <span className={`status-badge ${status}`}>
      {status === "available" ? <CheckCircle2 size={14} /> : <AlertCircle size={14} />}
      {statusLabel(status)}
    </span>
  );
}

function ToastView({ toast }: { toast: Toast | null }) {
  if (!toast) return null;
  return (
    <div className={`toast ${toast.tone}`}>
      {toast.tone === "success" ? <CheckCircle2 size={18} /> : <AlertCircle size={18} />}
      {toast.message}
    </div>
  );
}
