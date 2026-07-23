# Agentic Flow — Visual Workflow Builder

A visual, drag-and-drop platform for building and running AI / automation workflows,
in the spirit of n8n, Flowise, Langflow, and Dify. Drop nodes on a canvas, connect
them, configure each one, and press **Run** — the backend executes the graph and
streams live status back to the browser.

- **Frontend:** React 19 · React Flow · Zustand · Tailwind + shadcn/ui
- **Backend:** FastAPI · MongoDB (Motor) · Python 3.13
- **AI:** AWS Bedrock — Claude + Amazon Nova, selectable per node

---

## Prerequisites

Install these once before running:

| Tool | Version | Check |
|---|---|---|
| **Python** | 3.11+ (3.13 used here) | `python --version` |
| **Node.js** | 18+ (24 used here) | `node --version` |
| **MongoDB** | 6+, running on `localhost:27017` | `mongosh --eval "db.runCommand({ping:1})"` |

You also need **AWS credentials with Bedrock access** for the AI nodes. Everything
else (Start, Set Variable, Template, Logic, …) runs without any cloud access.

---

## 1. Configuration

Two config files hold every setting. Both are git-ignored — never commit them.

**`backend/.env`**

```env
MONGO_URL=mongodb://localhost:27017
DB_NAME=agentic_workflow
CORS_ORIGINS=*
LLM_SERVICE_TYPE=bedrock
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your-key-id
AWS_SECRET_ACCESS_KEY=your-secret
```

**`frontend/.env`**

```env
REACT_APP_BACKEND_URL=http://localhost:8001
```

> The AI nodes call AWS Bedrock. Without valid `AWS_*` values the app still runs —
> only the AI Agent / Chat Model nodes will error at run time.

---

## 2. Run the backend

From the project root, in one terminal:

```powershell
# activate the bundled virtual environment
.\myenv\Scripts\Activate.ps1

# (first time only) install dependencies
pip install -r backend\requirements.txt

# start the API on port 8001
cd backend
uvicorn server:app --host 0.0.0.0 --port 8001 --reload
```

On startup the backend connects to MongoDB, seeds the node catalog, and (on the
very first run) adds a couple of example workflows.

**Check it's up:**

```powershell
curl http://localhost:8001/api/health
```

---

## 3. Run the frontend

In a second terminal:

```powershell
cd frontend

# (first time only) install dependencies
npm install

# start the dev server on port 3000
npm start
```

Then open **http://localhost:3000**.

---

## Ports

| Service | URL |
|---|---|
| Frontend (web app) | http://localhost:3000 |
| Backend (API) | http://localhost:8001/api |
| Health check | http://localhost:8001/api/health |
| MongoDB | mongodb://localhost:27017 |

---

## First workflow

1. Open http://localhost:3000 and click **New Workflow**.
2. Drag a **Start** node, then **Set Variable**, **AI Agent**, **End** onto the canvas.
3. Connect them left to right (drag from a node's right dot to the next node's left dot).
4. Select each node and fill in its settings in the right-hand panel.
5. Press **Run** — nodes light up as they execute and logs stream in live.
6. Use **Export** to download the workflow as a portable, human-readable JSON file,
   and **Import** to load one back.

---

## Project layout

```
Workflow-Based-Tool/
├── backend/          FastAPI app + execution engine
│   ├── server.py       app entry (uvicorn target)
│   ├── routers/        HTTP API (workflows, executions, nodes, shared)
│   ├── services/       execution engine, node handlers, seeding, validation
│   ├── core/           central settings (reads .env)
│   └── .env            backend config (not committed)
├── frontend/         React + React Flow editor
│   ├── src/pages/      screens (workflow list, editor, shared view)
│   ├── src/components/ canvas node, palette, config panel, logs
│   ├── src/store/      Zustand state (nodes, edges, run status)
│   ├── src/lib/        node styling, portable workflow JSON
│   └── .env            frontend config (not committed)
└── architecture/     design + implementation docs
```

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| Backend won't start, `ServerSelectionTimeoutError` | MongoDB isn't running on `localhost:27017`. Start it, then retry. |
| `ModuleNotFoundError` on start | Activate the venv and run `pip install -r backend\requirements.txt`. |
| Frontend loads but shows no nodes / can't save | Backend isn't up, or `frontend/.env`'s `REACT_APP_BACKEND_URL` is wrong. |
| AI Agent node errors at run time | Check the `AWS_*` values in `backend/.env` and that the account has Bedrock model access. |
| `npm start` fails on missing modules | Run `npm install` in `frontend/` first. |
| Port already in use | Change `--port` (backend) or set `PORT=3001` before `npm start` (frontend). |
```
