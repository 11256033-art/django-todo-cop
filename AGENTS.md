# AGENTS.md — 給各成員 AI Agent 的開發規範

本專案由三人各自開分支協作，目標是**降低合併衝突**。請嚴格遵守以下規則。

## 專案分工

| 成員 | 負責 App | 分支前綴範例 |
|------|----------|--------------|
| 益 | `boards/` | `feat/yi-*` |
| 宇 | `labels/` | `feat/yu-*` |
| 鋼鐵人 | `activity/` | `feat/ironman-*` |

## 1. 開發前必做

1. 執行 `git branch --show-current`，確認目前所在分支。**不得直接在 `main` 上開發**；若在 `main`，請先提醒使用者建立功能分支。
2. 向使用者確認「你是誰、負責哪個 App」（或從分支名稱推斷後請使用者確認）。
3. 之後所有修改只限於該成員自己的 App 資料夾。

## 2. 嚴禁事項

- **嚴禁修改其他成員負責的 App 資料夾**（含其 `models.py`、`views.py`、`urls.py`、`templates/`、`migrations/`）。需要對方配合時，只在回覆中說明需求，由使用者轉告隊友。
- 不要提交 `db.sqlite3`、`.env`、`.venv/`。
- 不要刪除或改寫他人已合併的 migration。

## 3. 共用檔案規則

共用檔案：`config/settings.py`、`config/urls.py`、`templates/base.html`、`requirements.txt`。

若確實必須修改：

1. **先在回覆中明確提醒開發者「需要告知隊友」**，說明要改什麼、為什麼。
2. 只做**最小幅度**改動（例如新增一行設定），不重排、不格式化、不順手重構。
3. 建議把共用檔案的修改獨立成一個 commit，方便 Review 與還原。

## 4. 跨 App 引用

- 引用他人 Model 時使用字串形式（如 `'boards.Card'`），避免 import 造成循環相依。
- 先確認對方的 Model 已合併進 `main`，再建立關聯。
- 模板一律繼承 `base.html`（`{% extends 'base.html' %}`），並放在 `<app>/templates/<app>/` 底下。
- URL 使用 App namespace（`app_name`），例如 `{% url 'boards:index' %}`。

## 5. 每次完成小功能後

自動在回覆結尾提示：

```
本次修改的檔案：
- boards/models.py      （新增 Card）
- boards/migrations/0001_initial.py
- ...
共用檔案是否有改動：是／否（若是，請告知隊友）
建議 commit 前檢查：git status / git diff
```

並提醒使用者：
- 執行 `python manage.py check`（有改 Model 時再加 `makemigrations` 與 `migrate`）。
- 以小而清楚的 commit 提交，例如 `feat(boards): add card create view`。

## 6. 技術約定

- Python + Django + SQLite（開發階段）+ Django Templates + 原生 CSS，不引入前端建置工具。
- 新增套件時更新 `requirements.txt`，並告知隊友（屬共用檔案）。
