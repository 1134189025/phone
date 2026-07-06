# 私用接码管理网站

本项目是一个本机运行的接码管理工具。后端使用 FastAPI 和 SQLite 保存手机号、提取网址和验证码记录；前端使用 React、Vite、Tailwind 风格 CSS 和 lucide 图标提供简洁界面。

## 启动

1. 复制 `.env.example` 为 `.env`，设置 `APP_PASSWORD` 和 `SESSION_SECRET`。
2. 安装后端依赖：

```powershell
python -m pip install -r backend/requirements.txt
```

3. 安装前端依赖：

```powershell
cd frontend
npm install
```

4. 启动后端：

```powershell
cd ..
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

5. 启动前端：

```powershell
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

打开 `http://127.0.0.1:5173`，用 `.env` 里的 `APP_PASSWORD` 登录。

## 导入格式

每行一个手机号和提取网址：

```text
13185167992----https://fucheng.dpdns.org/newApi/iuLyLqjs
```

号码第一位会按国际区号处理，所以 `13185167992` 会在页面显示并复制为 `+1 3185167992`。
也可以导入 `+1 3185167992----https://...`，系统会规范化后保存。

重复导入同一个手机号时，会更新提取网址并把该手机号重新设为可用。

## 验证

```powershell
python -m pytest
cd frontend
npm run build
```
