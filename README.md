# 簡易待辦看板（Trello 簡化版）

Django + SQLite + Django Templates 的 3 人 Git/GitHub 協作練習專案。
目標是在「模組邊界清楚」的前提下，讓三人各自開分支開發而少有合併衝突。

目前只有**最小可執行骨架**：三個 App 都只有佔位頁面，功能留待各自分支開發。

## 分工

| 成員 | App | 負責功能 | 建議分支命名 |
|------|-----|----------|--------------|
| 益 | `boards/` | 看板與任務卡片 CRUD、移動狀態（待辦 / 進行中 / 已完成） | `feat/yi-board-crud` |
| 宇 | `labels/` | 標籤管理、關鍵字搜尋、條件篩選 | `feat/yu-labels-search` |
| 鋼鐵人 | `activity/` | 成員指派、操作紀錄（Activity Log） | `feat/ironman-activity-log` |

共用檔案（改動前請先通知隊友，且只做最小改動）：
`config/settings.py`、`config/urls.py`、`templates/base.html`

## 專案結構

```
config/       專案設定、首頁（共用）
templates/    共用模板 base.html、home.html
boards/       益
labels/       宇
activity/     鋼鐵人
```

## 本地環境啟動

Windows（PowerShell）：

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

macOS / Linux：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

開啟 http://127.0.0.1:8000/ 即可。`db.sqlite3` 已被 `.gitignore` 忽略，每個人都用自己的本機資料庫。

## Git 協作流程小抄

```bash
# 1. 開始前：同步最新 main，並開新分支
git checkout main
git pull origin main
git checkout -b feat/yi-board-crud

# 2. 開發，小步提交
git add boards/
git commit -m "feat(boards): add card model"

# 3. 推上遠端
git push -u origin feat/yi-board-crud

# 4. 到 GitHub 發 Pull Request（base: main ← compare: 你的分支）
# 5. 至少一位隊友 Review 通過後，Merge（建議 Squash and merge）
# 6. 合併後同步本機 main，並刪除舊分支
git checkout main
git pull origin main
git branch -d feat/yi-board-crud

# 開發途中想同步別人已合併的內容：
git fetch origin
git merge origin/main     # 或 git rebase origin/main
```

### Model 與 migration 的衝突注意

- 每個 App 的 migration 只放在自己的 App 內，不要跨 App 改動。
- 若需引用他人的 Model（例如 `activity` 要指向 `boards.Card`），請先確認對方已合併到 `main`，再用字串 `'boards.Card'` 做 ForeignKey。
- 合併後若 migration 編號衝突，執行 `python manage.py makemigrations --merge`。
