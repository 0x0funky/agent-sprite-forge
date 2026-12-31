# 生成路徑、供應商與 API key

[README](../../README.zh-TW.md) · [English](../routes-and-keys.md) | 繁體中文

每一張生成的圖、每一支影片都經過 `generate2dmedia/scripts/route_media.py`。它依下面的順序嘗試，並回報實際用了哪條路徑：

| 順序 | 路徑 | 圖片 | 影片 | 何時使用 |
|---|---|---|---|---|
| 1 | **API**：你設定的 key | OpenAI、Google Gemini、xAI、BytePlus Seedream、fal.ai（參考圖編輯） | xAI、BytePlus Seedance、fal.ai（Kling v3、Veo 3.1、Luma、MiniMax、Wan、Vidu、LTX）；Google Gemini Omni 只在指定 `--route gemini` 時使用 | 只要設定了 key 就用。設定 key 就代表你同意，所以不會每次再問 |
| 2 | **本機 CLI**：你自己已登入的 Codex、Antigravity 或 Grok | 依序是 Codex `image_gen`（最多 8 張參考圖）、Antigravity 的生圖模型（參考圖以檔案傳入；它的 JPEG 會轉成 PNG 發佈）、Grok 單次生圖或改圖 | Grok ACP 模式的圖生影片（6 或 10 秒） | 沒有 key，或每個 API 路徑都因帳號原因拒絕（沒有 key、認證、額度、速率限制）。用的是你的訂閱額度，從不用 API key |
| 3 | **程式繪圖**（`codeart2d`） | 程式繪製的像素 sprite、向量圖、特效、tiles | 骨架動畫 | 最後手段：只有完全沒有路徑（`no-route`，exit 3）或你明確要求程式繪圖時才用，並一律標明是程式繪製 |

`python "<generate2dmedia>/scripts/route_media.py" resolve --kind image` 會印出這次會走的路徑；`forge_doctor.py` 列出哪些 key 已設定（只顯示有或沒有，絕不顯示 key）與實際的順序。被內容審核拒絕、或可能已經花了錢的結果，絕不會換一條路徑重試。

## 支援的供應商

| 供應商 | Key 變數 | 圖片 | 影片 | 能否固定最後一幀 | 備註 |
|---|---|---|---|---|---|
| OpenAI | `OPENAI_API_KEY` | 生成與編輯，16 張參考圖，原生透明背景 | 無 | 不適用 | 預設 `gpt-image-2.5-sunburst` |
| Google Gemini | `GOOGLE_API_KEY` 或 `GEMINI_API_KEY` | 生成與編輯，14 張參考圖 | Omni，只在指定 `--route gemini` 時使用，3–15 秒 | 可以，最長 10 秒 | Pro 模型給 hero 原畫用；有 SynthID 浮水印；Omni 會把原畫補邊成 16:9 |
| xAI | `XAI_API_KEY` | 生成與編輯，5 張參考圖 | 1–15 秒，480p–1080p | 可以（1.5 在 480p 或 720p），最多 4 個 keyframe | Lite 模型做草稿 |
| BytePlus ModelArk | `ARK_API_KEY` | Seedream 生成與編輯，10 張參考圖 | Seedance，4–15 秒 | 可以 | 需先啟用模型；不接受真人臉 |
| fal.ai | `FAL_KEY` | 參考圖編輯（Nano Banana 2 與 Pro、Seedream 5、GPT Image 2） | Kling v3、Veo 3.1、Luma Ray 3.2、MiniMax H3、Wan 3.0、Vidu Q3、LTX-2.5 | 每個精選模型都可以 | Veo 與 LTX 會把原畫補邊成 16:9，並記錄裁切框 |

送出前，每個模型的限制都會先對照 [capabilities.json](../../skills/generate2dmedia/references/capabilities.json) 檢查；模型接不了的請求會附上原因跳過，或附註說明後調整（例如把影片長度調到模型支援的長度）。每支影片發布時都去掉音軌。詳見 [route-media.md](../../skills/generate2dmedia/references/route-media.md)、[api-usage.md](../../skills/generate2dmedia/references/api-usage.md)、[provider-survey.md](../../skills/generate2dmedia/references/provider-survey.md)、[cli-routes.md](../../skills/generate2dmedia/references/cli-routes.md)。

## 設定 API key

每個供應商只讀自己的 key，來源是環境變數，或使用者設定資料夾裡的一個 JSON 檔（絕不放在專案裡）；兩者都有時以環境變數為準。

| 系統 | 設定檔 |
|---|---|
| Windows | `%APPDATA%\agent-sprite-forge\config.json` |
| macOS、Linux | `~/.config/agent-sprite-forge/config.json`（或 `$XDG_CONFIG_HOME/agent-sprite-forge/config.json`） |

```json
{
  "OPENAI_API_KEY": "sk-...",
  "GEMINI_API_KEY": "...",
  "XAI_API_KEY": "xai-...",
  "ARK_API_KEY": "...",
  "FAL_KEY": "key-id:key-secret",
  "providers": {"order": {"image": ["gemini", "openai"], "video": ["byteplus"]}}
}
```

每個欄位都是選填。`providers.order` 把你偏好的供應商排在前面；`models` 可依供應商與等級指定模型。Key 只在行程內讀取：不會被印出、記錄、寫入、放進命令列或交給子行程，也絕不會拿別家供應商的 key 來用。在 macOS 與 Linux 上請把檔案設成私有（`chmod 600`）。

## 花費紀錄

每次呼叫（付費或本機）都會在 `<project>/.forge/ledger.jsonl` 寫一行，含預估金額、供應商的 job id 與產出檔的 sha256；每個輸出資料夾都保留一份 `job.json`。除非你自己設定，否則沒有上限：`--budget-usd`、`--max-calls`、`FORGE_MAX_PAID_REQUESTS`，本機路徑用 `FORGE_SESSION_IMAGES` / `FORGE_SESSION_VIDEOS`。`media_ledger.py summary` 顯示總計。

## Antigravity CLI，能生圖，也能當 agent

Google 的 Antigravity CLI（`agy`）跟 Codex CLI 一樣內建生圖模型，現在它是一條本機生圖路徑 `antigravity-cli`：用你自己的登入與訂閱額度，從不用 API key。它能生圖，也能吃參考圖改圖（原畫、用改圖修掉小問題），不做影片。沒有 API key 時，生圖依序試 Codex、Antigravity、Grok；用 `--route antigravity-cli` 可以直接指定。安裝 `agy` 後在你自己的終端機開一次 `agy` 登入，`forge_doctor.py` 就會列出這條路徑。細節見 [cli-routes.md](../../skills/generate2dmedia/references/cli-routes.md#antigravity-local-cli)。

它也能自己做完整件事。[裝好](./tools.md#安裝) skills、給一個要求，Antigravity CLI 就自己規劃、生圖、去背、檢查，做出一座石燈籠（18x48 像素、15 色、邊緣俐落），大約七分鐘，一次就成。這是在一台 Windows 電腦上做的一個小物件；影片還是要靠 Grok 或 API key。
