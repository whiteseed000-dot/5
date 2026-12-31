# app3.py（更新版，同步至網站 v1.18.1，不含 v1.9 影子追蹤）
# 以你原本的 app3.py 為基礎，新增：
# 1. 「低基期盤整篩選」：全市場/追蹤清單、盤整年數 N 可調、準備起漲分數
# 2. 篩選目的選單：保守找低基期 / 平衡（位置40、均量1000、位階TL以下）/
#    長盤整（N=5）/ 找準備起漲 / 自訂
# 3. 篩選運算已併入本檔案，單一檔案即可替換，不需 screener.py
# 4. 「每日篩選快照變化」：新進榜/連續入選/掉出榜，存 MyWatchlist 的 screener_snapshots 分頁
# 5. 「突破提醒」：掃描目前帳號追蹤清單最近 5 個交易日的突破/跌破季線訊號
# 6. 「起漲分數回測」：過去約一年 9 個時間點、之後 60 日報酬、分組比較
# 7. v1.11 新規則（自訂可調、預設關）：只看有配息、排除處置/全額交割/
#    營收大衰退、最低 20 日平均成交金額；結果表含殖利率/成交金額欄
# 8. v1.12 突破確認標記：近 5 日突破前 60 日高點標 🚀，可只看突破確認
# 9. 🔥 強勢突破掃描 + 🔄 產業輪動（全市場，與低基期互補）
# 10. v1.13.0 盤中即時價掃描（低基期/強勢）：盤中不寫快照、仍比對收盤快照
# 11. v1.13.1 產業位階低檔未啟動清單；v1.13.2 上市/上櫃清單完整性防護
# 12. v1.13.3 產業清單載入分析/加入追蹤按鈕
# 13. v1.13.4 盤中價改鉅亨 cnyes（MIS 補漏）、盤中突破即時訊號、主畫面取價時間
# 14. v1.13.5 突破提醒盤中即時價判斷
# 15. v1.13.6 共振排行榜/所有標的狀態/多指標雷達盤中即時價；
#     成交量顯示實際累積量（不標示），估算全日量只用於量比判斷
# 16. v1.14.0 👀 掉出榜但接近突破追蹤區（距前60日高點 5% 內、掉出原因、
#     盤中突破即時標記；不改篩選條件、不寫入快照）
# 17. v1.15.0 🌙 月K低檔盤整候選：月K低檔長期盤整、接近上緣
#     起漲前預兆評分、盤中即時價同步
# 18. v1.15.2 月K「包含已起漲」開關（預設關）+「需月均線轉強」開關；
#     v1.15.3 月K篩選目的切換：保守長盤整/平衡/接近突破/已起漲追蹤/自訂
# 19. v1.15.4 名稱補正（空白/純數字以官方清單校正）+ nan 防護
#     （Yahoo 盤中未完成 bar Close=NaN 剔除、退回最後有效收盤）
# 20. v1.16.0 🪪 個股判讀卡（低基期/掉出榜追蹤/強勢/產業輪動/月K
#     選股下方共用顯示：狀態/趨勢/位階/型態/殖利率/注意點/觸發與轉弱價）
# 21. v1.16.1 主畫面圖表下方「顯示個股判讀卡」開關（預設關）；
#     文字移除（快照儲存說明等），全站不加該類聲明，之後不加
# 22. v1.16.2 判讀卡開啟速度優化（判讀定義/顯示文字不變）：官方端點
#     平行抓取、名稱/產業共用同一份快取、主畫面日K 3.5 年重用已載入
#     df/型態、metrics 依代號+資料日期快取
# 23. v1.17.0 📉 跌深反彈候選：上升趨勢股突然跌深（斜率為正、
#     位階 TL-1SD 以下、近120日大幅回檔）；五模式切換、盤中即時價、
#     不寫每日快照。v1.17.1 跌深中改 TL-2SD 以下（z≤-2）＋空結果修復；
#     v1.17.2「近120日曾跌破 TL-2SD」開關（preset 鎖定開啟、自訂可關、
#     結果表「近120日最低z」欄、歷史不足但現 z≤-2 放行）＋月K/跌深反彈分隔線
# 24. v1.18.0 🔺 K線強訊號：全市場/僅追蹤清單掃主畫面三角形
#     強訊號（分數 5–7），日/週/月週期（預設週）、方向/最低分數/
#     新鮮度/均量/排除金融股/只看已確認（預設關）/盤中即時價開關，
#     形成中/已確認標示，不寫每日快照。v1.18.1 一次掃描同時算
#     日/週/月三週期，切換週期即時套用不用重新掃描；切換範圍
#     （全市場/僅追蹤清單）仍需重新掃描並註明
# 註：v1.15.1 為網站版 screener 模組快取修復，app3 單檔無此問題、無需同步。
# 註：v1.9 影子追蹤（保守版/量增封頂版對照分數）未同步，僅網站測試；
#     快照表頭維持 14 欄相容網站版，app3 新快照影子欄留空、舊值透傳保留。
# 需求套件：streamlit, yfinance, pandas, numpy, scipy, plotly, gspread, google-auth, requests

import json
import re
import urllib.request

import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
from scipy import stats
import plotly.graph_objects as go
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import time
import random
from plotly.subplots import make_subplots

# Google Sheets 相關套件為選用：沒裝或沒設定 secrets 時自動改用本機 fallback
try:
    import gspread
    from google.oauth2.service_account import Credentials
except Exception:
    gspread = None
    Credentials = None

# --- 低基期盤整篩選模組（原 screener.py，已併入單一檔案）---
TWSE_LIST_URL = "https://openapi.twse.com.tw/v1/opendata/t187ap03_L"
TPEX_LIST_URL = "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O"

# 證交所 / 櫃買中心產業別代碼：17 = 金融保險業（兩邊一致）
FINANCIAL_INDUSTRY_CODE = "17"

# 證交所 / 櫃買中心產業別代碼對照（07 化學工業、13 電子工業、19 綜合、
# 34 電子商務為舊代碼，保留對照以免歷史資料對不到名稱）
INDUSTRY_NAMES = {
    "01": "水泥工業", "02": "食品工業", "03": "塑膠工業", "04": "紡織纖維",
    "05": "電機機械", "06": "電器電纜", "07": "化學工業", "08": "玻璃陶瓷",
    "09": "造紙工業", "10": "鋼鐵工業", "11": "橡膠工業", "12": "汽車工業",
    "13": "電子工業", "14": "建材營造", "15": "航運業", "16": "觀光餐旅",
    "17": "金融保險", "18": "貿易百貨", "19": "綜合", "20": "其他",
    "21": "化學工業", "22": "生技醫療業", "23": "油電燃氣業",
    "24": "半導體業", "25": "電腦及週邊設備業", "26": "光電業",
    "27": "通信網路業", "28": "電子零組件業", "29": "電子通路業",
    "30": "資訊服務業", "31": "其他電子業", "32": "文化創意業",
    "33": "農業科技", "34": "電子商務", "35": "綠能環保",
    "36": "數位雲端", "37": "運動休閒", "38": "居家生活",
}


def industry_name(code):
    """產業代碼轉中文名稱；空值或未知代碼回傳「未分類」。"""
    code = str(code or "").strip()
    return INDUSTRY_NAMES.get(code, "未分類")

_ORDINARY_CODE = re.compile(r"^\d{4}$")


def _fetch_json(url, timeout=30):
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 (stock-screener)"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _is_ordinary_share(code):
    """普通股：4 碼數字，排除 ETF（00 開頭）與存託憑證（91 開頭）。"""
    return bool(_ORDINARY_CODE.match(code)) and not code.startswith(("00", "91"))


# 全市場清單完整性門檻：上市+上櫃普通股約 1,995 檔，
# 任一邊抓不到只剩約 1,092 檔（僅上市）或約 900 檔（僅上櫃）
UNIVERSE_MIN_TOTAL = 1800


def _fetch_json_retry(url, attempts=3, timeout=30, delays=(1, 3)):
    """抓 JSON 並重試（間隔遞增）；空清單視為失敗一併重試。
    全部失敗時拋出最後一次例外。"""
    last_exc = None
    for i in range(attempts):
        try:
            data = _fetch_json(url, timeout=timeout)
            if isinstance(data, list) and data:
                return data
            last_exc = ValueError(f"清單回傳異常：{type(data).__name__}")
        except Exception as e:
            last_exc = e
        if i < attempts - 1:
            time.sleep(delays[min(i, len(delays) - 1)])
    raise last_exc


def _fetch_json_parallel(urls):
    """多個官方 OpenAPI 端點平行抓取（v1.16.2 判讀卡冷開啟優化）。

    回傳與 urls 同序的 list[(data, ok)]：成功 (資料, True)、
    失敗 (None, False)。呼叫端仍依原順序套用結果，定義/優先序不變，
    只是冷抓取時間由各端點循序相加改為約等於最慢的一個端點。
    """
    def _one(url):
        try:
            data = _fetch_json(url)
        except Exception:
            return None, False
        # 這些端點都應回傳 list；格式異常視同抓取失敗降級（與循序版
        # 套用時拋例外被 catch 的結果相同）
        return (data, True) if isinstance(data, list) else (None, False)

    if len(urls) <= 1:
        return [_one(u) for u in urls]
    with ThreadPoolExecutor(max_workers=len(urls)) as pool:
        return list(pool.map(_one, urls))


def _parse_twse_list(rows):
    stocks = []
    for row in rows:
        code = str(row.get("公司代號", "")).strip()
        if not _is_ordinary_share(code):
            continue
        stocks.append(
            {
                "code": code,
                "name": str(row.get("公司簡稱", "")).strip(),
                "ticker": f"{code}.TW",
                "market": "上市",
                "industry": str(row.get("產業別", "")).strip(),
            }
        )
    return stocks


def _parse_tpex_list(rows):
    stocks = []
    for row in rows:
        code = str(row.get("SecuritiesCompanyCode", "")).strip()
        if not _is_ordinary_share(code):
            continue
        stocks.append(
            {
                "code": code,
                "name": str(row.get("CompanyAbbreviation", "")).strip(),
                "ticker": f"{code}.TWO",
                "market": "上櫃",
                "industry": str(row.get("SecuritiesIndustryCode", "")).strip(),
            }
        )
    return stocks


def universe_status(stocks):
    """清單完整性檢查。回傳 dict：
    {complete, total, twse, tpex, missing（缺的市場清單）, message}
    總數 < 1800 或缺上市/上櫃任一邊視為不完整。"""
    twse = sum(1 for s in stocks if s.get("market") == "上市")
    tpex = sum(1 for s in stocks if s.get("market") == "上櫃")
    total = len(stocks)
    missing = []
    if twse == 0:
        missing.append("上市")
    if tpex == 0:
        missing.append("上櫃")
    complete = total >= UNIVERSE_MIN_TOTAL and not missing
    if complete:
        message = ""
    elif total == 0:
        message = "清單不完整（上市與上櫃皆抓取失敗，0 檔），結果不完整"
    elif missing == ["上櫃"]:
        message = f"清單不完整（僅上市，{total} 檔），結果不完整"
    elif missing == ["上市"]:
        message = f"清單不完整（僅上櫃，{total} 檔），結果不完整"
    else:
        message = (f"清單不完整（上市 {twse} 檔、上櫃 {tpex} 檔，"
                   f"共 {total} 檔），結果不完整")
    return {"complete": complete, "total": total, "twse": twse,
            "tpex": tpex, "missing": missing, "message": message}


def fetch_tw_stock_list_with_status():
    """
    取得上市 + 上櫃普通股清單（各自重試 3 次、間隔遞增）。

    回傳 (stocks, status)：stocks 為 list[dict]
    {code, name, ticker（Yahoo 格式）, market, industry}；
    status 為 universe_status() 的完整性檢查結果。
    任一來源重試後仍失敗時只回傳另一邊，status.complete 為 False。
    """
    # 上市/上櫃平行抓取（各自仍重試 3 次），套用順序不變（上市在前）
    def _fetch_list(url, parser):
        try:
            return parser(_fetch_json_retry(url))
        except Exception:
            return []

    with ThreadPoolExecutor(max_workers=2) as pool:
        twse_future = pool.submit(_fetch_list, TWSE_LIST_URL,
                                  _parse_twse_list)
        tpex_future = pool.submit(_fetch_list, TPEX_LIST_URL,
                                  _parse_tpex_list)
        stocks = twse_future.result() + tpex_future.result()

    # 去重（同一代號只留第一筆）
    seen = set()
    unique = []
    for s in stocks:
        if s["ticker"] in seen:
            continue
        seen.add(s["ticker"])
        unique.append(s)
    unique = sorted(unique, key=lambda s: s["code"])
    return unique, universe_status(unique)


def fetch_tw_stock_list():
    """取得上市 + 上櫃普通股清單（相容舊介面，只回傳清單）。"""
    stocks, _status = fetch_tw_stock_list_with_status()
    return stocks


def _calc_rsi(close, period=14):
    delta = close.diff()
    gain = delta.where(delta > 0, 0).rolling(period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


# 註：v1.9 影子追蹤未同步至 app3（僅網站測試）；快照影子欄位僅相容讀寫、留空。


def _daily_trend_fields(df):
    """個股判讀卡共用日K欄位（強勢/月K metrics 補齊，與低基期同定義）：
    MA20/季線MA60/年線MA240、RSI14、MACD柱、前60日高點（不含今日）
    與距其%、近60日低點。df 需含 Close/High/Low 且已去除 NaN 收盤。"""
    close = df["Close"].astype(float)
    price = float(close.iloc[-1])
    def _ma(n):
        v = close.rolling(n).mean().iloc[-1] if len(close) >= n else np.nan
        return round(float(v), 2) if pd.notna(v) else None
    macd_line = (close.ewm(span=12, adjust=False).mean()
                 - close.ewm(span=26, adjust=False).mean())
    macd_hist = float((macd_line
                       - macd_line.ewm(span=9, adjust=False).mean()).iloc[-1])
    prev_high_60 = (float(df["High"].iloc[-61:-1].max())
                    if len(df) >= 61 else float(df["High"].max()))
    return {
        "MA20": _ma(20), "MA60": _ma(60), "MA240": _ma(240),
        "RSI14": round(float(_calc_rsi(close, 14).iloc[-1]), 1),
        "MACD柱": round(macd_hist, 3),
        "前60日高點": round(prev_high_60, 2),
        "距前60日高點%": (round((price / prev_high_60 - 1) * 100, 1)
                          if prev_high_60 > 0 else None),
        "近60日低點": round(float(df["Low"].tail(60).min()), 2),
    }


def analyze_ticker(df, years, intraday=False):
    """
    對單檔日 K（欄位 Open/High/Low/Close/Volume，index 為日期）計算盤整與起漲指標。

    years：盤整年數 N。區間統計只看最近 N 年（約 252*N 個交易日），
    均線等指標可用更長的歷史（下載時會多抓緩衝期）。
    intraday：最後一根為盤中即時價疊加的今日 bar。今日突破標記為
    「🚀 盤中突破（即時）」，不等收盤、不降級；收盤模式（或過去交易日）
    的突破標記為收盤確認。快照只在收盤模式寫入，記錄收盤確認旗標。
    資料不足（上市未滿 N 年或太少）回傳 None。
    """
    if df is None or len(df) == 0:
        return None

    df = df.dropna(subset=["Close"]).sort_index()
    # 去掉成交量為 0 且價格未變動的異常列（停牌等），避免污染均量
    df = df[df["Close"] > 0]
    if len(df) < 120:
        return None

    n_days = int(round(years * 252))
    if len(df) < n_days * 0.9:  # 上市未滿 N 年（容許停牌等少量缺漏）
        return None

    window = df.tail(n_days)
    close = df["Close"].astype(float)
    price = float(close.iloc[-1])
    data_date = df.index[-1]

    range_high = float(window["High"].max())
    range_low = float(window["Low"].min())
    if range_high <= range_low or range_low <= 0:
        return None

    range_pos = (price - range_low) / (range_high - range_low) * 100  # 區間位置 %
    dist_from_high = (price / range_high - 1) * 100                    # 距 N 年高點 %
    amplitude = (range_high - range_low) / range_low * 100             # 盤整振幅 %

    # 波動率：近 1 年日報酬年化標準差 %
    daily_ret = close.pct_change().tail(252).dropna()
    volatility = float(daily_ret.std() * np.sqrt(252) * 100) if len(daily_ret) > 20 else np.nan

    volume = df["Volume"].astype(float)
    avg_vol_20 = float(volume.tail(20).mean()) / 1000   # 張
    avg_vol_60 = float(volume.tail(60).mean()) / 1000   # 張
    vol_ratio = (avg_vol_20 / avg_vol_60) if avg_vol_60 > 0 else np.nan

    ma20 = float(close.rolling(20).mean().iloc[-1])
    ma60 = float(close.rolling(60).mean().iloc[-1])
    ma240 = float(close.rolling(240).mean().iloc[-1]) if len(close) >= 240 else np.nan
    ma20_prev = float(close.rolling(20).mean().iloc[-6]) if len(close) >= 26 else ma20

    high_60 = float(df["High"].tail(60).max())
    # 前 60 日高點（不含今日）：盤中突破/接近突破的門檻，
    # 與強勢掃描突破幅度同定義，避免今日自己的高點墊高門檻
    prev_high_60 = float(df["High"].iloc[-61:-1].max()) \
        if len(df) >= 61 else high_60
    dist_prev_high_60 = (price / prev_high_60 - 1) * 100 \
        if prev_high_60 > 0 else np.nan
    # 近 20 個交易日（含今日）曾經最接近/突破前 60 日高點的程度：
    # 供「掉出榜但接近突破」追蹤的退出遲滯判斷（曾進 5% 內、
    # 拉回但未跌破 10% 退出線仍追蹤），用同一次掃描資料計算
    recent_max_breakout_pct = dist_prev_high_60
    _highs = df["High"].astype(float).fillna(close).values
    _closes = close.values
    for _i in range(max(60, len(df) - 21), len(df)):
        _ref = float(np.max(_highs[_i - 60:_i]))
        if _ref > 0:
            _pct = (float(_closes[_i]) / _ref - 1) * 100
            if np.isnan(recent_max_breakout_pct) \
                    or _pct > recent_max_breakout_pct:
                recent_max_breakout_pct = _pct
    high_250 = float(df["High"].tail(250).max())
    low_250 = float(df["Low"].tail(250).min())

    rsi14 = float(_calc_rsi(close, 14).iloc[-1])
    macd_line = close.ewm(span=12, adjust=False).mean() - close.ewm(span=26, adjust=False).mean()
    macd_signal = macd_line.ewm(span=9, adjust=False).mean()
    macd_hist = float((macd_line - macd_signal).iloc[-1])
    macd_hist_prev = float((macd_line - macd_signal).iloc[-2])

    # 破底檢查：近 60 日低點貼著 N 年低點，代表還在破底而非盤整打底
    low_60 = float(df["Low"].tail(60).min())
    breaking_down = bool(low_60 <= range_low * 1.01 and price <= range_low * 1.05)

    # ---------- 突破確認標記（箱型突破再評估，2026-12-20） ----------
    # 定義：近 5 個交易日內，收盤首次站上「突破日之前 60 個交易日最高價」
    # （前一日收盤未站上同一門檻），且最新收盤仍守在門檻之上。
    # 量確認：突破當日量 >= 突破日前 20 日均量 1.2 倍（報告輕量確認版）。
    # 事件研究：低基期股突破前60日高點後 60 日中位數 +3.08%、勝率 66%，
    # 定位為優先關注標記，預設不影響入選。
    breakout_flag = False
    breakout_vol_flag = False
    breakout_days_ago = None
    breakout_pct = None
    breakout_vol_ratio = None
    breakout_label = ""
    high_series = df["High"].astype(float).fillna(close)
    n_rows = len(df)
    for i in range(n_rows - 1, n_rows - 6, -1):  # 最近 5 個交易日，由近而遠
        if i - 60 < 0:
            break
        ref_high = float(high_series.iloc[i - 60:i].max())
        if ref_high <= 0:
            continue
        if (float(close.iloc[i]) > ref_high
                and float(close.iloc[i - 1]) <= ref_high
                and price > ref_high):
            breakout_flag = True
            breakout_days_ago = n_rows - 1 - i
            breakout_pct = round((price / ref_high - 1) * 100, 1)
            prev20_vol = volume.iloc[i - 20:i].dropna()
            day_vol = volume.iloc[i]
            if len(prev20_vol) >= 15 and pd.notna(day_vol) and float(prev20_vol.mean()) > 0:
                breakout_vol_ratio = round(
                    float(day_vol) / float(prev20_vol.mean()), 2)
                breakout_vol_flag = breakout_vol_ratio >= 1.2
            if breakout_days_ago == 0 and intraday:
                when = "盤中突破（即時）"
            elif breakout_days_ago == 0:
                when = "今日突破（收盤確認）"
            else:
                when = f"{breakout_days_ago}天前突破（收盤確認）"
            breakout_label = f"🚀 {when}（{breakout_pct:+.1f}%）"
            if breakout_vol_flag:
                breakout_label += "・量確認"
            break

    # ---------- 樂活五線譜位階（與主分析相同算法：迴歸趨勢線 ±1、±2 標準差） ----------
    # 用最近 N 年視窗計算，與篩選的盤整年數一致，方便在結果表直接比較。
    win_close = window["Close"].astype(float).values
    x_axis = np.arange(len(win_close), dtype=float)
    slope, intercept = np.polyfit(x_axis, win_close, 1)
    tl_line = slope * x_axis + intercept
    tl_last = float(tl_line[-1])
    tl_std = float(np.std(win_close - tl_line))
    if tl_last > 0:
        tl_dev_pct = round((price - tl_last) / tl_last * 100, 1)
        if price > tl_last + 2 * tl_std:
            five_line_level, level_rank = "🔴 天價", 5
        elif price > tl_last + tl_std:
            five_line_level, level_rank = "🟠 偏高", 4
        elif price > tl_last:
            five_line_level, level_rank = "⚪ 合理", 3
        elif price > tl_last - tl_std:
            five_line_level, level_rank = "⚪ 合理", 2
        elif price > tl_last - 2 * tl_std:
            five_line_level, level_rank = "🔵 偏低", 1
        else:
            five_line_level, level_rank = "🟢 特價", 0
    else:
        tl_dev_pct = None
        five_line_level, level_rank = "—", None

    # ---------- 準備起漲評分（0–100） ----------
    # 分項分開記錄（季線、年線、均線、量增、接近高點、RSI、MACD），
    # 現行總分 = 分項加總（不變）。
    part_ma60 = part_ma240 = part_ma_align = part_volume = 0.0
    part_high = part_rsi = part_macd = 0.0
    signals = []

    if price > ma60:
        part_ma60 = 15
        signals.append("站上季線")
    if not np.isnan(ma240) and price > ma240:
        part_ma240 = 15
        signals.append("站上年線")

    if not np.isnan(ma240) and ma20 > ma60 > ma240:
        part_ma_align = 15
        signals.append("均線多頭排列")
    elif not np.isnan(ma240):
        ma_spread = (max(ma20, ma60, ma240) - min(ma20, ma60, ma240)) / price
        if ma_spread < 0.05 and ma20 > ma20_prev and price > ma20:
            part_ma_align = 10
            signals.append("均線糾結後轉強")

    if not np.isnan(vol_ratio):
        if vol_ratio >= 1.5:
            part_volume = 15
            signals.append(f"量增 {vol_ratio:.1f} 倍")
        elif vol_ratio >= 1.2:
            part_volume = 10
            signals.append(f"量增 {vol_ratio:.1f} 倍")
        elif vol_ratio >= 1.0:
            part_volume = 5

    if price >= high_60 * 0.995:
        part_high = 20
        signals.append("突破近60日高點")
    elif price >= high_60 * 0.97:
        part_high = 14
        signals.append("接近近60日高點")
    elif price >= high_250 * 0.95:
        part_high = 10
        signals.append("接近箱型上緣")

    if 50 <= rsi14 <= 70:
        part_rsi = 10
        signals.append(f"RSI {rsi14:.0f}")
    elif rsi14 > 70:
        part_rsi = 5
        signals.append(f"RSI {rsi14:.0f}（偏熱）")

    if macd_hist > 0:
        part_macd = 7
        if macd_hist > macd_hist_prev:
            part_macd += 3
        signals.append("MACD 翻紅")

    if breakout_flag:
        if intraday and breakout_days_ago == 0:
            signals.append("🚀盤中突破（即時）"
                           + ("（量確認）" if breakout_vol_flag else ""))
        else:
            signals.append("🚀突破確認（收盤確認）"
                           + ("（量確認）" if breakout_vol_flag else ""))

    score_parts = (part_ma60, part_ma240, part_ma_align, part_volume,
                   part_high, part_rsi, part_macd)
    score = sum(score_parts)

    return {
        "現價": round(price, 2),
        "區間位置%": round(range_pos, 1),
        "距N年高點%": round(dist_from_high, 1),
        "盤整振幅%": round(amplitude, 1),
        "波動率%": round(volatility, 1) if not np.isnan(volatility) else None,
        "20日均量(張)": int(round(avg_vol_20)),
        "量比20/60": round(vol_ratio, 2) if not np.isnan(vol_ratio) else None,
        "起漲分數": int(round(min(score, 100))),
        "分項_季線": part_ma60, "分項_年線": part_ma240,
        "分項_均線": part_ma_align, "分項_量增": part_volume,
        "分項_接近高點": part_high, "分項_RSI": part_rsi,
        "分項_MACD": part_macd,
        "五線譜位階": five_line_level,
        "位階序": level_rank,
        "偏離TL%": tl_dev_pct,
        "觸發訊號": "、".join(signals) if signals else "—",
        "突破確認": breakout_label,
        "突破確認旗標": breakout_flag,
        "盤中突破旗標": bool(intraday and breakout_flag
                              and breakout_days_ago == 0),
        "突破量確認旗標": breakout_vol_flag,
        "突破天數": breakout_days_ago,
        "突破幅度%": breakout_pct,
        "前60日高點": round(prev_high_60, 2),
        "距前60日高點%": (round(dist_prev_high_60, 1)
                          if not np.isnan(dist_prev_high_60) else None),
        "近20日最高突破幅度%": (
            round(recent_max_breakout_pct, 1)
            if recent_max_breakout_pct is not None
            and not np.isnan(recent_max_breakout_pct) else None),
        "突破量比": breakout_vol_ratio,
        "破底中": breaking_down,
        # 個股判讀卡共用欄位（與強勢/月K同定義，沿用本次掃描 metrics）
        "MA20": round(ma20, 2), "MA60": round(ma60, 2),
        "MA240": round(ma240, 2) if not np.isnan(ma240) else None,
        "RSI14": round(rsi14, 1), "MACD柱": round(macd_hist, 3),
        "近60日低點": round(low_60, 2),
        "資料日期": pd.Timestamp(data_date).strftime("%Y-%m-%d"),
    }


def download_history_batch(tickers, years, auto_adjust=False):
    """
    用 yfinance 批次下載日 K。
    多抓約 1.2 年緩衝，讓年線（MA240）與指標有足夠歷史。
    回傳 dict：ticker -> DataFrame（失敗或無資料者不放入）。
    """
    import yfinance as yf

    end = datetime.now()
    start = end - timedelta(days=int(years * 365) + 450)
    raw = yf.download(
        tickers,
        start=start,
        end=end,
        interval="1d",
        group_by="ticker",
        auto_adjust=auto_adjust,
        progress=False,
        threads=True,
    )
    result = {}
    if raw is None or len(raw) == 0:
        return result

    if len(tickers) == 1:
        df = raw.copy()
        if isinstance(df.columns, pd.MultiIndex):
            # 新版 yfinance 單檔也回傳 (ticker, 欄位) 兩層欄位；舊版為 (欄位, ticker)
            if tickers[0] in df.columns.get_level_values(0):
                df = df[tickers[0]].copy()
            else:
                df.columns = df.columns.get_level_values(0)
        if "Close" in df.columns and len(df.dropna(subset=["Close"])) > 0:
            result[tickers[0]] = df
        return result

    for ticker in tickers:
        try:
            df = raw[ticker].copy()
        except Exception:
            continue
        if "Close" not in df.columns:
            continue
        if len(df.dropna(subset=["Close"])) == 0:
            continue
        result[ticker] = df
    return result


# ==================================================
# 盤中即時價（鉅亨 cnyes 為主、證交所 MIS 補漏）
# ==================================================
# 2026-12-22 盤中實測：MIS 對雲端 IP 大量丟棄連線（30 次僅 3 次部分
# 成功，本機單檔/小批次/session cookie/Chrome UA 亦全數被斷線或逾時），
# 網站因此退回收盤。改採鉅亨 cnyes quote API 為主來源：上市+上櫃同一
# 端點（TWS:代號:STOCK）、200 檔一批，實測全市場 1,994 檔取得 1,913 檔
# （95.9%）、約 14 秒、熱門股報價時間距抓取約數秒至 1 分鐘（即時，
# 非 Yahoo 約 20 分鐘延遲；冷門股時間戳為最後成交時間，較舊屬正常）。
# cnyes 未取得者再以 MIS 小批次補漏（連續失敗即熔斷，避免拖慢掃描）；
# 兩者皆不足時呼叫端退回收盤。Yahoo intraday 實測覆蓋僅約 71–74% 且
# 延遲約 20 分鐘，不採用。盤中掃描以即時價疊加成今日 bar，
# 歷史區間仍用 Yahoo 日 K；盤中突破即時標記、不寫收盤快照。
MIS_QUOTE_URL = "https://mis.twse.com.tw/stock/api/getStockInfo.jsp"
CNYES_QUOTE_URL = "https://ws.api.cnyes.com/ws/api/v1/quote/quotes"
TAIPEI_TZ_OFFSET = timedelta(hours=8)  # 台灣無夏令時間，固定 UTC+8


def taipei_now():
    """台北目前時間（naive datetime），不依賴主機時區設定。"""
    return datetime.utcnow() + TAIPEI_TZ_OFFSET


def is_market_open(now=None):
    """台股整股交易時段：週一至週五 09:00–13:30（不含國定假日判斷，
    假日由報價日期與今天不符來把關）。"""
    now = now or taipei_now()
    if now.weekday() >= 5:
        return False
    minutes = now.hour * 60 + now.minute
    return 9 * 60 <= minutes <= 13 * 60 + 30


def _mis_channel(stock):
    """stock dict -> MIS ex_ch 代碼：上市 tse_2330.tw、上櫃 otc_6488.tw。"""
    ticker = str(stock.get("ticker", ""))
    code = str(stock.get("code") or ticker.split(".")[0])
    if ticker.endswith(".TWO") or stock.get("market") == "上櫃":
        return f"otc_{code}.tw"
    return f"tse_{code}.tw"


def _quote_float(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f > 0 else None


def _fetch_cnyes_quotes(stock_list, batch_size=200, pause_sec=0.3, retries=2):
    """鉅亨 cnyes 批次即時價。回傳 quotes dict（格式同 fetch_intraday_quotes）。
    欄位：6=最新價、12=最高、13=最低、19=開盤、21=昨收、
    200013=累計量（張）、200007=報價時間（epoch 秒）、200010=代號。
    只保留台北日期為今天的報價，避免昨日殘價疊到今日 bar。"""
    today = taipei_now().strftime("%Y-%m-%d")
    quotes = {}
    total = len(stock_list)
    for i in range(0, total, batch_size):
        batch = stock_list[i : i + batch_size]
        symbols = ",".join(f"TWS:{s['code']}:STOCK" for s in batch)
        rows = []
        for attempt in range(retries + 1):
            req = urllib.request.Request(
                f"{CNYES_QUOTE_URL}/{symbols}",
                headers={"User-Agent": "Mozilla/5.0",
                         "Referer": "https://www.cnyes.com/"},
            )
            try:
                with urllib.request.urlopen(req, timeout=25) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                rows = data.get("data") or []
                if rows:
                    break
            except Exception:
                rows = []
            if attempt < retries:
                time.sleep(1.0 + attempt)
        for row in rows:
            code = str(row.get("200010", "")).strip()
            price = _quote_float(row.get("6"))
            ts = row.get("200007")
            if not code or price is None or not ts:
                continue
            try:
                quote_dt = datetime.utcfromtimestamp(float(ts)) + TAIPEI_TZ_OFFSET
            except (TypeError, ValueError, OSError, OverflowError):
                continue
            if quote_dt.strftime("%Y-%m-%d") != today:
                continue
            quotes[code] = {
                "price": price,
                "open": _quote_float(row.get("19")) or price,
                "high": _quote_float(row.get("12")) or price,
                "low": _quote_float(row.get("13")) or price,
                "volume_lots": _quote_float(row.get("200013")) or 0.0,
                "prev_close": _quote_float(row.get("21")),
                "date": quote_dt.strftime("%Y-%m-%d"),
                "time": quote_dt.strftime("%H:%M:%S"),
                "source": "cnyes",
            }
        if i + batch_size < total and pause_sec > 0:
            time.sleep(pause_sec)
    return quotes


def _fetch_mis_quotes(stock_list, batch_size=50, pause_sec=0.5, timeout_sec=8):
    """證交所 MIS 批次即時價（補漏用）。連續 3 批失敗即熔斷，
    避免 MIS 封鎖雲端 IP 時每批逾時拖慢整個掃描。回傳 quotes dict。"""
    import urllib.parse

    quotes = {}
    consecutive_failures = 0
    total = len(stock_list)
    for i in range(0, total, batch_size):
        if consecutive_failures >= 3:
            break
        batch = stock_list[i : i + batch_size]
        ex_ch = "|".join(_mis_channel(s) for s in batch)
        url = (
            f"{MIS_QUOTE_URL}?ex_ch={urllib.parse.quote(ex_ch)}"
            f"&json=1&delay=0&_={int(time.time() * 1000)}"
        )
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (stock-screener)",
                "Referer": "https://mis.twse.com.tw/stock/index.jsp",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            rows = data.get("msgArray") or []
            if data.get("rtcode") not in (None, "0000") or not rows:
                raise ValueError(f"MIS rtcode={data.get('rtcode')}")
            consecutive_failures = 0
        except Exception:
            consecutive_failures += 1
            rows = []
        for row in rows:
            code = str(row.get("c", "")).strip()
            price = _quote_float(row.get("z"))
            if not code or price is None:
                continue
            d = str(row.get("d", "")).strip()
            quotes[code] = {
                "price": price,
                "open": _quote_float(row.get("o")) or price,
                "high": _quote_float(row.get("h")) or price,
                "low": _quote_float(row.get("l")) or price,
                "volume_lots": _quote_float(row.get("v")) or 0.0,
                "prev_close": _quote_float(row.get("y")),
                "date": f"{d[:4]}-{d[4:6]}-{d[6:8]}" if len(d) == 8 else d,
                "time": str(row.get("t", "")).strip(),
                "source": "mis",
            }
        if i + batch_size < total and pause_sec > 0:
            time.sleep(pause_sec)
    return quotes


def fetch_intraday_quotes(stock_list, batch_size=200, pause_sec=0.3):
    """
    批次抓盤中即時價：鉅亨 cnyes 為主、MIS 補漏。回傳 (quotes, meta)：
    quotes：{代號: {price, open, high, low, volume_lots, prev_close,
                    date(YYYY-MM-DD), time(HH:MM:SS), source}}
            無成交價者不放入，呼叫端該檔退回收盤。
    meta：{ok, failed, trade_date, quote_time, cnyes_ok, mis_ok, source}
    2026-12-22 盤中實測全市場 1,994 檔 cnyes 取得 95.9%、約 14 秒。
    """
    quotes = _fetch_cnyes_quotes(stock_list, batch_size=batch_size,
                                  pause_sec=pause_sec)
    cnyes_ok = len(quotes)
    missing = [s for s in stock_list if str(s["code"]) not in quotes]
    mis_ok = 0
    if missing:
        # 補漏上限：缺漏過多代表 cnyes 整體異常，MIS 熔斷機制會快速中止
        supplement = _fetch_mis_quotes(missing)
        for code, quote in supplement.items():
            if code not in quotes:
                quotes[code] = quote
                mis_ok += 1

    dates = [q["date"] for q in quotes.values() if q["date"]]
    times = [q["time"] for q in quotes.values() if q["time"]]
    if cnyes_ok and mis_ok:
        source = "鉅亨 cnyes 即時價（MIS 補漏）"
    elif cnyes_ok:
        source = "鉅亨 cnyes 即時價"
    elif mis_ok:
        source = "證交所 MIS 5 秒快照"
    else:
        source = ""
    meta = {
        "ok": len(quotes),
        "failed": len(stock_list) - len(quotes),
        "trade_date": max(dates) if dates else None,
        "quote_time": max(times) if times else None,
        "cnyes_ok": cnyes_ok,
        "mis_ok": mis_ok,
        "source": source,
    }
    return quotes, meta


# 盤中累計成交量佔全日比例的經驗曲線（台股量能 U 型：開盤與收盤量大）。
# 用來把盤中累計量估算成全日量，避免量比/突破量確認被低估；
# 開盤初期估算倍數大、誤差也大，故倍數上限 8 倍（約 09:20 前不再放大）。
_VOLUME_CURVE = [
    (9 * 60, 0.00), (9 * 60 + 30, 0.25), (10 * 60 + 30, 0.45),
    (11 * 60 + 30, 0.60), (12 * 60 + 30, 0.75), (13 * 60 + 30, 1.00),
]


def estimate_full_day_volume_lots(cumulative_lots, quote_time):
    """盤中累計量（張）-> 估算全日量（張）。quote_time 為 'HH:MM:SS'。"""
    if not cumulative_lots or cumulative_lots <= 0:
        return 0.0
    try:
        hh, mm = str(quote_time)[:5].split(":")
        minutes = int(hh) * 60 + int(mm)
    except (ValueError, AttributeError):
        return float(cumulative_lots)
    if minutes >= 13 * 60 + 30:
        return float(cumulative_lots)
    fraction = 0.0
    for (m0, f0), (m1, f1) in zip(_VOLUME_CURVE, _VOLUME_CURVE[1:]):
        if m0 <= minutes <= m1:
            fraction = f0 + (f1 - f0) * (minutes - m0) / (m1 - m0)
            break
    if fraction <= 0:
        return float(cumulative_lots)
    multiplier = min(1.0 / fraction, 8.0)
    return float(cumulative_lots) * multiplier


def overlay_intraday_bar(df, quote):
    """
    把 MIS 即時價疊加成今日 bar 回傳新 DataFrame（不改原 df）：
    - 歷史最後一根已是報價日（Yahoo 盤中部分更新）：以即時價取代該根
    - 歷史最後一根早於報價日：新增一根今日 bar
    - 報價日早於歷史最後一根（舊報價）：回傳 None，呼叫端退回收盤
    Close=最新成交價，Open/High/Low=當日已知值，
    Volume=累計量估算全日量（張→股）。
    """
    if df is None or len(df) == 0 or not quote:
        return None
    price = quote.get("price")
    if not price or price <= 0:
        return None
    try:
        quote_date = pd.Timestamp(quote["date"])
    except Exception:
        return None
    out = df.copy()
    last_date = pd.Timestamp(out.index[-1]).normalize()
    quote_day = quote_date.normalize()
    if quote_day < last_date:
        return None
    est_volume = estimate_full_day_volume_lots(
        quote.get("volume_lots", 0.0), quote.get("time", "")) * 1000
    bar = {
        "Open": quote.get("open") or price,
        "High": max(quote.get("high") or price, price),
        "Low": min(quote.get("low") or price, price),
        "Close": price,
        "Volume": est_volume,
    }
    if quote_day == last_date:
        for col, val in bar.items():
            if col in out.columns:
                out.iloc[-1, out.columns.get_loc(col)] = val
    else:
        new_row = {col: np.nan for col in out.columns}
        new_row.update({k: v for k, v in bar.items() if k in out.columns})
        out.loc[quote_day] = new_row
        out = out.sort_index()
    return out


def trim_history(df, years):
    """修剪歷史 K 線供快取：只留 OHLCV 與最近約 years 年 + 300 日緩衝
    （年線/RSI/MACD 需要），float32 降低快取記憶體。"""
    if df is None or len(df) == 0:
        return df
    cols = [c for c in ("Open", "High", "Low", "Close", "Volume")
            if c in df.columns]
    keep = int(round(years * 252)) + 300
    return df[cols].tail(keep).astype("float32")


def metrics_from_histories(stock_list, histories, years, intraday_quotes=None):
    """
    用已下載（可快取）的歷史 K 線計算低基期指標，不重新下載。
    intraday_quotes：fetch_intraday_quotes 的 quotes（可為 None）；
    有報價者疊加今日即時 bar 後重算，區間/位階/分數/突破皆以即時價為準。
    回傳 (指標 DataFrame, 統計 dict，含 intraday_applied 檔數)。
    """
    rows = []
    failed = 0
    applied = 0
    for stock in stock_list:
        df = histories.get(stock["ticker"])
        if df is None:
            failed += 1
            continue
        intraday_applied = False
        if intraday_quotes:
            quote = intraday_quotes.get(str(stock["code"]))
            overlaid = overlay_intraday_bar(df, quote) if quote else None
            if overlaid is not None:
                df = overlaid
                applied += 1
                intraday_applied = True
        try:
            metrics = analyze_ticker(df, years, intraday=intraday_applied)
        except Exception:
            metrics = None
        if metrics is None:
            failed += 1
            continue
        rows.append({
            "代號": stock["code"], "名稱": stock["name"],
            "市場": stock["market"],
            "產業": industry_name(stock["industry"]),
            "產業代碼": stock["industry"], "ticker": stock["ticker"],
            "盤中即時價套用": intraday_applied,
            **metrics,
        })
    stats = {"total": len(stock_list), "ok": len(rows), "failed": failed,
             "intraday_applied": applied}
    return pd.DataFrame(rows), stats


def momentum_metrics_from_histories(stock_list, histories, intraday_quotes=None):
    """強勢突破版：用已下載歷史（+可選盤中即時 bar）計算指標，不重新下載。"""
    rows = []
    failed = 0
    applied = 0
    for stock in stock_list:
        df = histories.get(stock["ticker"])
        if df is None:
            failed += 1
            continue
        intraday_applied = False
        if intraday_quotes:
            quote = intraday_quotes.get(str(stock["code"]))
            overlaid = overlay_intraday_bar(df, quote) if quote else None
            if overlaid is not None:
                df = overlaid
                applied += 1
                intraday_applied = True
        try:
            metrics = analyze_momentum_ticker(df, intraday=intraday_applied)
        except Exception:
            metrics = None
        if metrics is None:
            failed += 1
            continue
        rows.append({
            "代號": stock["code"], "名稱": stock["name"],
            "市場": stock["market"],
            "產業": industry_name(stock["industry"]),
            "產業代碼": stock["industry"], "ticker": stock["ticker"],
            **metrics,
        })
    stats = {"total": len(stock_list), "ok": len(rows), "failed": failed,
             "intraday_applied": applied}
    return pd.DataFrame(rows), stats


def scan_stocks(stock_list, years, batch_size=50, pause_sec=1.0, progress_cb=None, auto_adjust=False, intraday_quotes=None):
    """
    掃描股票清單，回傳 (指標 DataFrame, 統計 dict)。
    stock_list：fetch_tw_stock_list() 格式的 list[dict]。
    progress_cb(done, total)：進度回呼（給 Streamlit 進度條用），可為 None。
    """
    frames = []
    failed = 0
    applied = 0
    total = len(stock_list)

    for i in range(0, total, batch_size):
        batch = stock_list[i : i + batch_size]
        tickers = [s["ticker"] for s in batch]
        try:
            histories = download_history_batch(tickers, years, auto_adjust=auto_adjust)
        except Exception:
            histories = {}
        chunk_df, chunk_stats = metrics_from_histories(
            batch, histories, years, intraday_quotes=intraday_quotes)
        if not chunk_df.empty:
            frames.append(chunk_df)
        failed += chunk_stats["failed"]
        applied += chunk_stats["intraday_applied"]

        if progress_cb is not None:
            progress_cb(min(i + batch_size, total), total)
        if i + batch_size < total and pause_sec > 0:
            time.sleep(pause_sec)

    df_result = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    stats = {"total": total, "ok": len(df_result), "failed": failed,
             "intraday_applied": applied}
    return df_result, stats


# ==================================================
# 起漲分數回測：分數高，之後真的比較會漲嗎？
# ==================================================
# 做法（避免未來函數）：回到過去幾個時間點，只用當時以前的資料
# 重新計算篩選指標與起漲分數，通過目前門檻的股票，再看它之後
# 60 個交易日的實際報酬。最後依分數分組比較。
BACKTEST_OFFSETS = tuple(range(300, 59, -30))  # 距今交易日數：過去約一年、每 30 日一個時間點，共 9 個
BACKTEST_HORIZON = 60                   # 往後看的交易日數


def _passes_thresholds(metrics, thresholds):
    """metrics 是否通過篩選門檻（與網站結果表的過濾條件一致）。"""
    if metrics["區間位置%"] > thresholds["max_pos"]:
        return False
    if metrics["盤整振幅%"] > thresholds["max_amp"]:
        return False
    vol = metrics["波動率%"]
    if vol is None or vol > thresholds["max_vol"]:
        return False
    if metrics["20日均量(張)"] < thresholds["min_avg_vol"]:
        return False
    if thresholds.get("exclude_breakdown") and metrics["破底中"]:
        return False
    return True


def backtest_ticker(df, years, thresholds, offsets=BACKTEST_OFFSETS,
                    horizon=BACKTEST_HORIZON):
    """
    對單檔股票做歷史回測，回傳 list[dict]（每個通過門檻的時間點一筆）：
    {回測日期, 起漲分數, 之後60日報酬%}
    只用回測日期（含）以前的資料計算指標，不偷看未來。
    """
    if df is None or len(df) == 0:
        return []
    df = df.dropna(subset=["Close"]).sort_index()
    df = df[df["Close"] > 0]
    close = df["Close"].astype(float)

    rows = []
    for offset in offsets:
        idx = len(df) - 1 - offset
        exit_idx = idx + horizon
        if idx < 120 or exit_idx >= len(df):
            continue
        try:
            metrics = analyze_ticker(df.iloc[: idx + 1], years)
        except Exception:
            metrics = None
        if metrics is None or not _passes_thresholds(metrics, thresholds):
            continue
        entry = float(close.iloc[idx])
        exit_price = float(close.iloc[exit_idx])
        if entry <= 0:
            continue
        rows.append(
            {
                "回測日期": pd.Timestamp(df.index[idx]).strftime("%Y-%m-%d"),
                "起漲分數": metrics["起漲分數"],
                "之後60日報酬%": round((exit_price / entry - 1) * 100, 1),
            }
        )
    return rows


def backtest_stocks(stock_list, years, thresholds, batch_size=50,
                    pause_sec=1.0, progress_cb=None, auto_adjust=False):
    """
    對股票清單做回測，回傳 (明細 DataFrame, 統計 dict)。
    thresholds：{max_pos, max_amp, max_vol, min_avg_vol,
                 exclude_financial, exclude_breakdown}
    """
    rows = []
    failed = 0
    total = len(stock_list)

    for i in range(0, total, batch_size):
        batch = stock_list[i : i + batch_size]
        tickers = [s["ticker"] for s in batch]
        try:
            histories = download_history_batch(tickers, years, auto_adjust=auto_adjust)
        except Exception:
            histories = {}

        for stock in batch:
            if (thresholds.get("exclude_financial")
                    and stock["industry"] == FINANCIAL_INDUSTRY_CODE):
                continue
            df = histories.get(stock["ticker"])
            if df is None:
                failed += 1
                continue
            for row in backtest_ticker(df, years, thresholds):
                rows.append(
                    {
                        "代號": stock["code"],
                        "名稱": stock["name"],
                        "產業": industry_name(stock["industry"]),
                        **row,
                    }
                )

        if progress_cb is not None:
            progress_cb(min(i + batch_size, total), total)
        if i + batch_size < total and pause_sec > 0:
            time.sleep(pause_sec)

    df_result = pd.DataFrame(rows)
    stats = {"total": total, "samples": len(rows), "failed": failed}
    return df_result, stats


def summarize_backtest(detail_df):
    """
    依起漲分數分組彙總回測明細，回傳 DataFrame：
    分數組別 / 樣本數 / 平均60日報酬% / 中位數60日報酬% / 上漲比例% / 漲幅≥10%比例%
    沒有樣本的組別不列出。
    """
    buckets = [
        (50, 101, "50 分以上（準備起漲）"),
        (30, 50, "30–49 分"),
        (0, 30, "0–29 分"),
    ]
    rows = []
    if detail_df is None or detail_df.empty:
        return pd.DataFrame(rows)
    for low, high, label in buckets:
        part = detail_df[
            (detail_df["起漲分數"] >= low) & (detail_df["起漲分數"] < high)
        ]["之後60日報酬%"]
        if part.empty:
            continue
        rows.append(
            {
                "分數組別": label,
                "樣本數": int(len(part)),
                "平均60日報酬%": round(float(part.mean()), 1),
                "中位數60日報酬%": round(float(part.median()), 1),
                "上漲比例%": round(float((part > 0).mean() * 100), 0),
                "漲幅≥10%比例%": round(float((part >= 10).mean() * 100), 0),
            }
        )
    return pd.DataFrame(rows)


# ==================================================
# 每日篩選快照：新進榜 / 掉出榜 / 連續入選
# ==================================================
# 快照格式（純 dict，不依賴 Streamlit / Google Sheets）：
# {
#   "key": 條件識別字串（範圍+目的+門檻摘要），不同條件各自成一條歷史
#   "data_date": "2026-12-18"（行情資料日期）
#   "summary": 人看的條件摘要, "preset": 篩選目的, "scope": 篩選範圍,
#   "items": {代號: {"name": 名稱, "score": 起漲分數, "pos": 區間位置%,
#                     "shadow_conservative": 保守版影子分數,
#                     "shadow_volume_cap": 量增封頂版影子分數（上限90）,
#                     "breakout": 突破確認旗標 True/False/None（舊快照）,
#                     "breakout_vol": 突破量確認旗標 True/False/None}}
# }
# 同一 key + 同一 data_date 視為同一次快照，重跑會覆蓋、不重複累計。


def make_snapshot_key(scope, preset, years, thresholds, only_rising=False,
                      min_score=50, adjusted=False):
    """把篩選條件組成識別字串；條件不同，快照歷史分開比較。"""
    return "|".join([
        str(scope), str(preset), f"N={years}",
        f"pos<={thresholds['max_pos']}", f"amp<={thresholds['max_amp']}",
        f"vol<={thresholds['max_vol']}", f"avgvol>={thresholds['min_avg_vol']}",
        f"exfin={int(bool(thresholds.get('exclude_financial')))}",
        f"exbd={int(bool(thresholds.get('exclude_breakdown')))}",
        f"level<={thresholds.get('level_max', '-')}",
        f"rising={int(bool(only_rising))}:{min_score if only_rising else '-'}",
        f"adj={int(bool(adjusted))}",
        # 新規則僅在非預設時附加，維持既有快照歷史 key 不變
        f"div={int(bool(thresholds.get('dividend_only')))}"
        if thresholds.get("dividend_only") else "",
        f"exrisk={int(bool(thresholds.get('exclude_risk')))}"
        if thresholds.get("exclude_risk") else "",
        f"amt>={thresholds.get('min_amount_wan')}"
        if thresholds.get("min_amount_wan") else "",
        # 突破確認：只看突破（+量確認）僅在開啟時附加，維持既有歷史 key
        ("breakout=1v" if thresholds.get("breakout_vol_confirm")
         else "breakout=1")
        if thresholds.get("breakout_only") else "",
    ]).rstrip("|")


def upsert_snapshot(history, snapshot):
    """把 snapshot 併入 history（list），同 key+data_date 覆蓋舊的。
    回傳依 (key, data_date) 排序的新 list，不修改原 list。
    app3 未同步 v1.9 影子追蹤：新快照影子欄為空時，保留被覆蓋的
    網站版快照同代號影子值，避免 app3 重跑同日同條件洗掉網站資料。"""
    for s in (history or []):
        if (s.get("key") == snapshot["key"]
                and s.get("data_date") == snapshot["data_date"]):
            for code, item in (snapshot.get("items") or {}).items():
                old_item = (s.get("items") or {}).get(code) or {}
                for f in ("shadow_conservative", "shadow_volume_cap"):
                    if item.get(f) is None and old_item.get(f) is not None:
                        item[f] = old_item[f]
    kept = [
        s for s in (history or [])
        if not (s.get("key") == snapshot["key"]
                and s.get("data_date") == snapshot["data_date"])
    ]
    kept.append(snapshot)
    kept.sort(key=lambda s: (s.get("key", ""), s.get("data_date", "")))
    return kept


def compare_snapshot(history, current):
    """
    把 current 快照與同條件的歷史比較，回傳 dict：
    {
      "prev_date": 上一次快照的資料日期（沒有歷史時 None）,
      "new": [{code,name,score,pos,streak=1}] 新進榜,
      "dropped": [{code,name,score,pos}] 掉出榜（分數為上次的）,
      "continuing": [{code,name,score,pos,streak,score_delta}] 連續入選,
    }
    streak = 含本次在內、連續出現在最近幾次快照的次數
    （快照只在執行篩選時建立，連續指的是連續快照、不是連續日曆天）。
    history 可包含 current 本身（同 key+data_date 會被排除，不跟自己比）。
    """
    same = [
        s for s in (history or [])
        if s.get("key") == current["key"]
        and s.get("data_date", "") < current["data_date"]
    ]
    same.sort(key=lambda s: s["data_date"])
    prev = same[-1] if same else None
    prev_items = prev["items"] if prev else {}
    cur_items = current.get("items") or {}

    def streak(code):
        count = 1  # 本次
        for snap in reversed(same):
            if code in (snap.get("items") or {}):
                count += 1
            else:
                break
        return count

    new, continuing = [], []
    for code, item in cur_items.items():
        row = {"code": code, "name": item.get("name", ""),
               "score": item.get("score"), "pos": item.get("pos"),
               "breakout": item.get("breakout"),
               "intraday_breakout": item.get("intraday_breakout"),
               "breakout_vol": item.get("breakout_vol")}
        if prev is None or code not in prev_items:
            row["streak"] = 1 if prev is None else streak(code)
            new.append(row)
        else:
            prev_score = prev_items[code].get("score")
            row["streak"] = streak(code)
            row["score_delta"] = (
                None if prev_score is None or item.get("score") is None
                else round(item["score"] - prev_score, 1)
            )
            continuing.append(row)

    dropped = [
        {"code": code, "name": item.get("name", ""),
         "score": item.get("score"), "pos": item.get("pos"),
         "breakout": item.get("breakout"),
         "breakout_vol": item.get("breakout_vol")}
        for code, item in prev_items.items() if code not in cur_items
    ]
    new.sort(key=lambda r: -(r["score"] or 0))
    continuing.sort(key=lambda r: (-r["streak"], -(r["score"] or 0)))
    dropped.sort(key=lambda r: -(r["score"] or 0))
    return {
        "prev_date": prev["data_date"] if prev else None,
        "new": new, "dropped": dropped, "continuing": continuing,
    }

# ==================================================
# 掉出榜但接近突破追蹤（v1.14.0）
# ==================================================
# 背景：股票轉強後可能因位階升破上限等原因掉出低基期榜，
# 盤中突破前 60 日高點時低基期掃描反而看不到它（例：1210 大成
# 2026-12-22 位階升到 TL 以上掉出平衡榜，距高點僅約 1.1%）。
# 不改篩選條件，另列追蹤區：同條件快照歷史曾入選、目前掉出、
# 且接近突破者。用同一次掃描的全市場 metrics 計算，不額外抓資料；
# 盤中即時價模式下 metrics 已疊即時價，現價站上高點即標盤中突破。
# 進出規則：
# - 進入：距前 60 日高點 5% 內（距高點% >= -5，含已突破 >0）
# - 退出：距高點跌破 10%（< -10）；曾在近 20 日進到 5% 內、
#   目前在 -10%~-5% 之間者仍追蹤（遲滯，避免在門檻邊緣閃爍）
# - 退出：掉出超過 20 個交易日（以最後入選快照日期與本次資料
#   日期之間的平日數估算，國定假日會略高估）
# - 重新入選（回到篩選結果）即離開追蹤區（主結果表已看得到）
TRACKING_NEAR_PCT = 5.0        # 接近突破：距前 60 日高點 5% 內
TRACKING_EXIT_PCT = 10.0       # 退出線：距高點跌破 10%
TRACKING_MAX_DROPPED_DAYS = 20  # 掉出超過 20 個交易日不再追蹤
TRACKING_COLUMNS = ["代號", "名稱", "現價", "前60日高點", "距前60日高點%",
                    "起漲分數", "五線譜位階", "偏離TL%", "掉出原因",
                    "最後入選", "掉出約交易日", "突破標記", "ticker"]


def _drop_reasons(row, thresholds, dividend_codes=None, risk_codes=None):
    """目前 metrics 未通過哪幾項篩選門檻（掉出原因），回傳文字 list。"""
    reasons = []

    def _num(key):
        v = row.get(key)
        try:
            f = float(v)
        except (TypeError, ValueError):
            return None
        return None if np.isnan(f) else f

    pos, max_pos = _num("區間位置%"), thresholds.get("max_pos")
    if pos is not None and max_pos is not None and pos > max_pos:
        reasons.append(f"區間位置 {pos:.1f}% > {max_pos}%")
    amp, max_amp = _num("盤整振幅%"), thresholds.get("max_amp")
    if amp is not None and max_amp is not None and amp > max_amp:
        reasons.append(f"盤整振幅 {amp:.1f}% > {max_amp}%")
    vol, max_vol = _num("波動率%"), thresholds.get("max_vol")
    if max_vol is not None and (vol is None or vol > max_vol):
        reasons.append("波動率無資料" if vol is None
                       else f"波動率 {vol:.1f}% > {max_vol}%")
    avg_vol = _num("20日均量(張)")
    min_avg = thresholds.get("min_avg_vol")
    if avg_vol is not None and min_avg is not None and avg_vol < min_avg:
        reasons.append(f"20日均量 {avg_vol:,.0f} 張 < {min_avg} 張")
    if thresholds.get("exclude_financial") \
            and str(row.get("產業代碼", "")) == FINANCIAL_INDUSTRY_CODE:
        reasons.append("金融股（預設排除）")
    if thresholds.get("exclude_breakdown") and row.get("破底中"):
        reasons.append("破底中")
    level_max = thresholds.get("level_max")
    level_rank = _num("位階序")
    if level_max not in (None, "-") and level_rank is not None \
            and level_rank > float(level_max):
        dev = _num("偏離TL%")
        dev_txt = f"（偏離TL {dev:+.1f}%）" if dev is not None else ""
        # 位階序 3 與 2 同為「⚪ 合理」，序 3 在 TL 以上、序 2 在 TL 以下
        level_txt = str(row.get("五線譜位階", "—"))
        if level_rank == 3:
            level_txt += "（TL以上）"
        reasons.append(
            f"位階 {level_txt}{dev_txt}"
            f"超過上限 {thresholds.get('level_label') or '位階上限'}")
    if thresholds.get("only_rising"):
        score, min_score = _num("起漲分數"), thresholds.get("min_score", 50)
        if score is not None and score < min_score:
            reasons.append(f"起漲分數 {score:.0f} < {min_score}")
    if thresholds.get("dividend_only") and dividend_codes is not None \
            and str(row.get("代號", "")) not in dividend_codes:
        reasons.append("無配息紀錄")
    if thresholds.get("exclude_risk") and risk_codes is not None \
            and str(row.get("代號", "")) in risk_codes:
        reasons.append("處置/全額交割/營收大衰退")
    min_amount = thresholds.get("min_amount_wan") or 0
    price = _num("現價")
    if min_amount > 0 and avg_vol is not None and price:
        amount = avg_vol * 1000 * price / 10000
        if amount < min_amount:
            reasons.append(f"成交金額約 {amount:,.0f} 萬 < {min_amount:,} 萬")
    if thresholds.get("breakout_only"):
        flag_key = ("突破量確認旗標" if thresholds.get("breakout_vol_confirm")
                    else "突破確認旗標")
        if not row.get(flag_key):
            reasons.append("未突破確認（量確認）"
                           if thresholds.get("breakout_vol_confirm")
                           else "未突破確認")
    return reasons


def dropped_near_breakout(history, current, metrics_df, thresholds,
                          dividend_codes=None, risk_codes=None,
                          near_pct=TRACKING_NEAR_PCT,
                          exit_pct=TRACKING_EXIT_PCT,
                          max_dropped_days=TRACKING_MAX_DROPPED_DAYS):
    """
    掉出榜但接近突破追蹤清單，回傳 DataFrame（TRACKING_COLUMNS）。

    history：快照歷史（可含 current 本身，同 key 且 data_date 不早於
    本次者排除，避免跟自己比）；current：本次快照 dict（key/data_date/
    items 為本次入選）；metrics_df：同一次掃描的全市場指標表（含
    前60日高點/距前60日高點%/盤中即時價套用欄，盤中模式已疊即時價）；
    thresholds：本次篩選門檻（與 make_snapshot_key 同一 dict，可另帶
    only_rising/min_score/level_label 供掉出原因說明）。
    dividend_codes/risk_codes：有配息/利空代號集合，None 表示該過濾
    本次未套用或資料抓取失敗，掉出原因不列該項。
    """
    if metrics_df is None or metrics_df.empty \
            or "距前60日高點%" not in metrics_df.columns:
        return pd.DataFrame(columns=TRACKING_COLUMNS)
    current_date = str(current.get("data_date", ""))
    same = [s for s in (history or [])
            if s.get("key") == current.get("key")
            and s.get("data_date", "") < current_date]
    if not same:
        return pd.DataFrame(columns=TRACKING_COLUMNS)
    same.sort(key=lambda s: s["data_date"])

    last_seen = {}
    for snap in same:
        for code, item in (snap.get("items") or {}).items():
            last_seen[str(code)] = (snap["data_date"], item)

    current_codes = {str(c) for c in (current.get("items") or {})}
    metrics_by_code = {}
    for _, row in metrics_df.iterrows():
        metrics_by_code.setdefault(str(row["代號"]), row)

    rows = []
    for code, (seen_date, _item) in last_seen.items():
        if code in current_codes:
            continue  # 已回到榜上，主結果表看得到
        row = metrics_by_code.get(code)
        if row is None:
            continue  # 本次掃描無此檔資料（失敗/不在範圍），無法判斷
        try:
            dropped_days = int(np.busday_count(seen_date, current_date))
        except (ValueError, TypeError):
            continue
        dropped_days = max(dropped_days, 1)
        if dropped_days > max_dropped_days:
            continue
        dist = row.get("距前60日高點%")
        try:
            dist = float(dist)
        except (TypeError, ValueError):
            continue
        if np.isnan(dist) or dist < -exit_pct:
            continue
        recent_max = row.get("近20日最高突破幅度%")
        try:
            recent_max = float(recent_max)
        except (TypeError, ValueError):
            recent_max = dist
        if np.isnan(recent_max):
            recent_max = dist
        if dist < -near_pct and recent_max < -near_pct:
            continue  # 未接近突破，且近 20 日也沒進到 5% 內

        if dist > 0:
            if row.get("盤中即時價套用"):
                label = f"🚀 盤中突破（即時）（{dist:+.1f}%）"
            elif row.get("突破確認旗標"):
                label = f"🚀 已突破（收盤確認）（{dist:+.1f}%）"
            else:
                label = f"🚀 已站上前60日高點（{dist:+.1f}%）"
        elif dist >= -near_pct:
            label = "接近突破"
        else:
            label = "追蹤中（曾接近突破）"
        reasons = _drop_reasons(row, thresholds, dividend_codes, risk_codes)
        rows.append({
            "代號": code,
            "名稱": str(row.get("名稱", "")),
            "現價": row.get("現價"),
            "前60日高點": row.get("前60日高點"),
            "距前60日高點%": round(dist, 1),
            "起漲分數": row.get("起漲分數"),
            "五線譜位階": row.get("五線譜位階", "—"),
            "偏離TL%": row.get("偏離TL%"),
            "掉出原因": "、".join(reasons) if reasons else "未通過目前篩選",
            "最後入選": seen_date,
            "掉出約交易日": dropped_days,
            "突破標記": label,
            "ticker": row.get("ticker", ""),
        })
    if not rows:
        return pd.DataFrame(columns=TRACKING_COLUMNS)
    result = pd.DataFrame(rows, columns=TRACKING_COLUMNS)
    return result.sort_values(
        ["距前60日高點%", "起漲分數"], ascending=[False, False],
    ).reset_index(drop=True)



# ==================================================
# 突破提醒：追蹤清單最近 5 個交易日的新鮮訊號
# ==================================================
# 與 app.py「多指標雷達掃描」（五線譜位階偏低/偏高 + RSI/MACD 轉強轉弱）不同，
# 這裡專看「剛發生」的突破事件，訊號必須在最近 5 個交易日內出現，
# 且最新收盤仍維持（沒有跌回去）才列入提醒：
# - 剛站上季線：最近 5 日內收盤由下往上穿越 MA60，且最新收盤仍在季線上
# - 突破前60日高點：最近 5 日內收盤突破「突破日之前 60 個交易日」的最高價
#   （不含突破日當天，避免用含當日的 60 日高點自我比較），
#   且最新收盤仍在該高點之上；取最近一次符合的突破日
# - 量能放大：最新成交量 >= 前 20 日均量 1.5 倍，且當日收盤較前一日上漲；
#   指數（^TWII / ^VIX 等 ^ 開頭）量能不具意義，不判量能、量比回傳 None
# - 警示（與突破分開標示）：剛跌破季線，最近 5 日內由上往下穿越 MA60，
#   且最新收盤仍在季線下
BREAKOUT_FRESH_DAYS = 5      # 新鮮訊號視窗（交易日）
BREAKOUT_MIN_ROWS = 65       # 至少 60 日基準 + 5 日視窗，資料不足不判
VOLUME_SPIKE_RATIO = 1.5     # 量能放大門檻（最新量 / 前 20 日均量）


def _is_index_ticker(ticker):
    """指數代號（^TWII、^VIX 等）：成交量缺失或不具意義，不判量能訊號。"""
    return str(ticker or "").startswith("^")


def detect_breakout_signals(df, ticker="", name="", intraday=False):
    """
    對單檔日 K（欄位 Open/High/Low/Close/Volume，index 為日期）偵測突破訊號。

    回傳 dict：代號 / ticker / 名稱 / 現價 / 資料日期 / 訊號（突破訊號清單，
    含訊號日期）/ 警示訊號 / 訊號數 / 強度（= 突破訊號數）/ 強度標籤 /
    距季線% / 距前60日高點%（最新收盤 vs 最新日之前 60 個交易日最高價）/
    今日量比（最新量 / 前 20 日均量，指數或量能資料異常時為 None）。
    資料不足（少於 65 個交易日）或無有效收盤價時回傳 None；
    無訊號時仍回傳 dict，訊號與警示清單為空（供掃描統計成功檔數）。
    intraday：最後一根為盤中即時價疊加的今日 bar（量為累計量估算
    全日量）；今日發生的訊號標示「盤中即時」，不等收盤。
    """
    if df is None or "Close" not in getattr(df, "columns", []):
        return None
    work = df.copy()
    work = work[~work.index.duplicated(keep="last")].sort_index()
    close = pd.to_numeric(work["Close"], errors="coerce")
    work = work[close.notna() & (close > 0)]
    if len(work) < BREAKOUT_MIN_ROWS:
        return None

    close = pd.to_numeric(work["Close"], errors="coerce").astype(float)
    if "High" in work.columns:
        high = pd.to_numeric(work["High"], errors="coerce").fillna(close)
    else:
        high = close
    if "Volume" in work.columns:
        volume = pd.to_numeric(work["Volume"], errors="coerce")
    else:
        volume = pd.Series(np.nan, index=work.index)

    price = float(close.iloc[-1])
    ma60 = close.rolling(60).mean()
    ma60_last = float(ma60.iloc[-1])
    n = len(work)
    fresh = range(n - BREAKOUT_FRESH_DAYS, n)  # 最近 5 個交易日的 index 位置

    def _date_str(pos):
        return pd.Timestamp(work.index[pos]).strftime("%Y-%m-%d")

    signals = []
    warnings = []

    # --- 剛站上 / 跌破季線（取視窗內最近一次穿越） ---
    cross_up = cross_down = None
    for i in fresh:
        prev_close, prev_ma = float(close.iloc[i - 1]), float(ma60.iloc[i - 1])
        cur_close, cur_ma = float(close.iloc[i]), float(ma60.iloc[i])
        if prev_close <= prev_ma and cur_close > cur_ma:
            cross_up = i
        if prev_close >= prev_ma and cur_close < cur_ma:
            cross_down = i
    if cross_up is not None and price > ma60_last:
        if intraday and cross_up == n - 1:
            signals.append("⚡ 盤中剛站上季線（即時）")
        else:
            signals.append(f"剛站上季線（{_date_str(cross_up)}）")
    if cross_down is not None and price < ma60_last:
        if intraday and cross_down == n - 1:
            warnings.append("⚡ 盤中剛跌破季線（即時）")
        else:
            warnings.append(f"剛跌破季線（{_date_str(cross_down)}）")

    # --- 突破前 60 日高點（基準為突破日之前 60 個交易日最高價） ---
    for i in reversed(list(fresh)):
        ref_high = float(high.iloc[i - 60:i].max())
        if ref_high > 0 and float(close.iloc[i]) > ref_high and price > ref_high:
            if intraday and i == n - 1:
                signals.append("🚀 盤中突破前60日高點（即時）")
            else:
                signals.append(f"突破前60日高點（{_date_str(i)}）")
            break

    # --- 量能放大（只看最新一日；指數不判） ---
    vol_ratio = None
    if not _is_index_ticker(ticker):
        prev20 = volume.iloc[-21:-1].dropna()
        latest_vol = volume.iloc[-1]
        if len(prev20) >= 15 and pd.notna(latest_vol) and float(latest_vol) > 0:
            avg_vol = float(prev20.mean())
            if avg_vol > 0:
                vol_ratio = float(latest_vol) / avg_vol
        if (vol_ratio is not None and vol_ratio >= VOLUME_SPIKE_RATIO
                and price > float(close.iloc[-2])):
            if intraday:
                signals.append(f"量能放大 {vol_ratio:.1f} 倍（盤中估算）")
            else:
                signals.append(f"量能放大 {vol_ratio:.1f} 倍")

    ref_high_latest = float(high.iloc[-61:-1].max())  # 最新日之前 60 日最高價
    strength = len(signals)
    strength_label = {0: "無", 1: "★ 弱", 2: "★★ 中", 3: "★★★ 強"}.get(
        strength, "★★★ 強")
    code = str(ticker or "")
    for suffix in (".TW", ".TWO"):
        if code.endswith(suffix):
            code = code[: -len(suffix)]
            break
    return {
        "代號": code,
        "ticker": ticker,
        "名稱": name or ticker,
        "現價": round(price, 2),
        "資料日期": _date_str(n - 1),
        "訊號": signals,
        "警示訊號": warnings,
        "訊號數": strength,
        "強度": strength,
        "強度標籤": strength_label,
        "距季線%": round((price / ma60_last - 1) * 100, 2) if ma60_last > 0 else None,
        "距前60日高點%": (
            round((price / ref_high_latest - 1) * 100, 2)
            if ref_high_latest > 0 else None
        ),
        "今日量比": round(vol_ratio, 2) if vol_ratio is not None else None,
        "盤中即時": bool(intraday),
    }


def scan_breakout_alerts(watchlist, years=1, intraday=True):
    """
    掃描追蹤清單的突破提醒。
    watchlist：dict（ticker -> 名稱），涵蓋 .TW / .TWO / ETF / ^TWII / ^VIX。
    用 download_history_batch 批次下載約 1 年（另含其內建緩衝期）日 K，
    單檔失敗或資料不足跳過、不崩潰。
    回傳 (提醒清單, 統計 dict)：
    - 提醒清單只含最近 5 日有突破或警示訊號的標的，依突破訊號數由多到少排序
    - 統計：total 涵蓋檔數 / ok 成功檔數 / failed 失敗檔數 /
      alerts 有突破訊號檔數 / warnings 有警示檔數 /
      data_date 成功標的中最新資料日期 / failed_tickers 失敗代號清單 /
      intraday_applied 套用即時價檔數 / quote_time / trade_date /
      source 報價來源 / message 退回收盤原因（套用即時價時為空字串）
    intraday=True 且盤中：台股標的以即時價（鉅亨 cnyes 為主、MIS 補漏）
    疊加今日 bar 判斷，量為累計量估算全日量；指數（^ 開頭）無即時價，
    維持收盤判斷。非盤中/休市/即時價取得不足一半：退回收盤並在
    stats["message"] 說明。歷史為未還原股價，與即時價同基準。
    """
    items = list((watchlist or {}).items())
    stats = {
        "total": len(items), "ok": 0, "failed": 0,
        "alerts": 0, "warnings": 0,
        "data_date": None, "failed_tickers": [],
        "intraday_applied": 0, "quote_time": None, "trade_date": None,
        "source": "", "message": "",
    }
    if not items:
        return [], stats

    try:
        histories = download_history_batch([t for t, _ in items], years)
    except Exception:
        histories = {}

    # --- 盤中即時價（台股標的；指數維持收盤判斷） ---
    quotes = {}
    if intraday:
        eligible = [
            {"code": t.split(".")[0], "name": name, "ticker": t,
             "market": "上櫃" if t.endswith(".TWO") else "上市",
             "industry": ""}
            for t, name in items if t.endswith((".TW", ".TWO"))
        ]
        if not is_market_open():
            stats["message"] = "目前非盤中交易時段（09:00–13:30），本次以收盤價判斷。"
        elif not eligible:
            stats["message"] = "追蹤清單無台股標的，本次以收盤價判斷。"
        else:
            try:
                fetched, meta = fetch_intraday_quotes(eligible)
            except Exception:
                fetched, meta = {}, {}
            today = taipei_now().strftime("%Y-%m-%d")
            if meta.get("trade_date") != today:
                stats["message"] = "今日尚無盤中報價（可能為休市日），本次以收盤價判斷。"
            elif meta.get("ok", 0) < len(eligible) * 0.5:
                stats["message"] = "盤中即時價取得檔數不足，本次退回收盤判斷。"
            else:
                quotes = fetched
                stats["quote_time"] = meta.get("quote_time")
                stats["trade_date"] = meta.get("trade_date")
                stats["source"] = meta.get("source", "")

    alerts = []
    for ticker, name in items:
        df = histories.get(ticker)
        result = None
        if df is not None:
            applied = False
            if quotes and ticker.endswith((".TW", ".TWO")):
                overlaid = overlay_intraday_bar(
                    df, quotes.get(ticker.split(".")[0]))
                if overlaid is not None:
                    df = overlaid
                    applied = True
                    stats["intraday_applied"] += 1
            try:
                result = detect_breakout_signals(
                    df, ticker, name, intraday=applied)
            except Exception:
                result = None
        if result is None:
            stats["failed"] += 1
            stats["failed_tickers"].append(ticker)
            continue
        stats["ok"] += 1
        if stats["data_date"] is None or result["資料日期"] > stats["data_date"]:
            stats["data_date"] = result["資料日期"]
        if result["訊號"] or result["警示訊號"]:
            alerts.append(result)

    alerts.sort(key=lambda r: (-r["訊號數"], str(r["ticker"])))
    stats["alerts"] = sum(1 for r in alerts if r["訊號"])
    stats["warnings"] = sum(1 for r in alerts if r["警示訊號"])
    return alerts, stats


# ==================================================
# 強勢突破掃描 + 產業輪動（全市場，與低基期篩選互補）
# ==================================================
# 強勢突破：找剛突破前 60 日高點、量能放大、站上季線/年線的股票（追強勢）。
# 產業輪動：用同一份全市場掃描結果，依產業彙總近 20/60 日報酬中位數、
# 上漲家數比例與強勢股檔數，看資金流向。掃描回傳全部股票的指標表，
# 過濾條件在介面端套用，調整門檻不用重新掃描。

def analyze_momentum_ticker(df, intraday=False):
    """
    對單檔日 K 計算強勢突破與產業輪動需要的指標。
    資料不足（少於約一年）回傳 None。五線譜位階用最近 3 年視窗
    （不足 3 年用全部歷史，至少 1 年），與低基期篩選 N=3 一致。
    intraday：最後一根為盤中即時價疊加的今日 bar；現價站上前 60 日
    高點即標記「🚀 盤中突破（即時）」，收盤模式標記收盤確認。
    """
    if df is None or len(df) == 0:
        return None
    df = df.dropna(subset=["Close"]).sort_index()
    df = df[df["Close"] > 0]
    if len(df) < 250:
        return None

    close = df["Close"].astype(float)
    price = float(close.iloc[-1])
    volume = df["Volume"].astype(float)
    avg_vol_20 = float(volume.tail(20).mean()) / 1000
    avg_vol_60 = float(volume.tail(60).mean()) / 1000
    vol_ratio = (avg_vol_20 / avg_vol_60) if avg_vol_60 > 0 else np.nan

    # 前 60 日高點：不含今天，避免「突破」被今天自己的高點墊高
    prev_high_60 = float(df["High"].iloc[-61:-1].max())
    breakout_pct = (price / prev_high_60 - 1) * 100 if prev_high_60 > 0 else np.nan
    high_250 = float(df["High"].tail(250).max())
    dist_year_high = (price / high_250 - 1) * 100 if high_250 > 0 else np.nan

    ma20 = float(close.rolling(20).mean().iloc[-1])
    ma60 = float(close.rolling(60).mean().iloc[-1])
    ma240 = float(close.rolling(240).mean().iloc[-1])
    above_ma60 = bool(price > ma60)
    above_ma240 = bool(price > ma240)

    ret_20 = (price / float(close.iloc[-21]) - 1) * 100
    ret_60 = (price / float(close.iloc[-61]) - 1) * 100

    # 五線譜位階（迴歸趨勢線 ±1、±2 標準差，標籤與原站一致）
    window = df.tail(756)
    win_close = window["Close"].astype(float).values
    x_axis = np.arange(len(win_close), dtype=float)
    slope, intercept = np.polyfit(x_axis, win_close, 1)
    tl_line = slope * x_axis + intercept
    tl_last = float(tl_line[-1])
    tl_std = float(np.std(win_close - tl_line))
    if tl_last > 0:
        tl_dev_pct = round((price - tl_last) / tl_last * 100, 1)
        if price > tl_last + 2 * tl_std:
            level = "🔴 天價"
        elif price > tl_last + tl_std:
            level = "🟠 偏高"
        elif price > tl_last - tl_std:
            level = "⚪ 合理"
        elif price > tl_last - 2 * tl_std:
            level = "🔵 偏低"
        else:
            level = "🟢 特價"
    else:
        tl_dev_pct = None
        level = "—"

    # 強度分數（0–100，透明加權，只當排序參考）：
    # 突破幅度 40（突破 5% 滿分）+ 量比 30（量比 2.0 滿分）
    # + 站上季線 15 + 站上年線 15
    strength = 0.0
    if not np.isnan(breakout_pct):
        strength += 40 * min(max(breakout_pct, 0) / 5.0, 1.0)
    if not np.isnan(vol_ratio):
        strength += 30 * min(max(vol_ratio - 1.0, 0) / 1.0, 1.0)
    strength += 15 if above_ma60 else 0
    strength += 15 if above_ma240 else 0

    signals = []
    if not np.isnan(breakout_pct) and breakout_pct >= 0:
        if intraday:
            signals.append(f"🚀 盤中突破（即時）前60日高點 {breakout_pct:+.1f}%")
        else:
            signals.append(f"突破前60日高點（收盤確認） {breakout_pct:+.1f}%")
    elif not np.isnan(breakout_pct) and breakout_pct >= -2:
        signals.append(f"接近前60日高點 {breakout_pct:+.1f}%")
    if dist_year_high >= -1:
        signals.append("接近一年高點")
    if not np.isnan(vol_ratio) and vol_ratio >= 1.2:
        signals.append(f"量增 {vol_ratio:.1f} 倍")
    if above_ma60:
        signals.append("站上季線")
    if above_ma240:
        signals.append("站上年線")
    if ma20 > ma60 > ma240:
        signals.append("均線多頭排列")

    return {
        "現價": round(price, 2),
        "突破幅度%": round(breakout_pct, 1) if not np.isnan(breakout_pct) else None,
        "盤中突破旗標": bool(intraday and not np.isnan(breakout_pct)
                              and breakout_pct >= 0),
        "距一年高點%": round(dist_year_high, 1),
        "量比20/60": round(vol_ratio, 2) if not np.isnan(vol_ratio) else None,
        "20日均量(張)": int(round(avg_vol_20)),
        "站上季線": above_ma60,
        "站上年線": above_ma240,
        "五線譜位階": level,
        "偏離TL%": tl_dev_pct,
        "強度分數": int(round(strength)),
        "近20日報酬%": round(ret_20, 1),
        "近60日報酬%": round(ret_60, 1),
        "觸發訊號": "、".join(signals) if signals else "—",
        **_daily_trend_fields(df),
        "資料日期": pd.Timestamp(df.index[-1]).strftime("%Y-%m-%d"),
    }


def scan_momentum_stocks(stock_list, batch_size=50, pause_sec=1.0,
                         progress_cb=None, auto_adjust=False, intraday_quotes=None):
    """
    全市場強勢突破掃描，回傳 (指標 DataFrame, 統計 dict)。
    回傳全部成功股票的指標（不先過濾），供強勢篩選與產業輪動共用。
    下載 3 年行情（另加緩衝），與低基期 N=3 掃描量級相同。
    """
    frames = []
    failed = 0
    applied = 0
    total = len(stock_list)
    for i in range(0, total, batch_size):
        batch = stock_list[i : i + batch_size]
        tickers = [s["ticker"] for s in batch]
        try:
            histories = download_history_batch(tickers, 3, auto_adjust=auto_adjust)
        except Exception:
            histories = {}
        chunk_df, chunk_stats = momentum_metrics_from_histories(
            batch, histories, intraday_quotes=intraday_quotes)
        if not chunk_df.empty:
            frames.append(chunk_df)
        failed += chunk_stats["failed"]
        applied += chunk_stats["intraday_applied"]
        if progress_cb is not None:
            progress_cb(min(i + batch_size, total), total)
        if i + batch_size < total and pause_sec > 0:
            time.sleep(pause_sec)
    df_result = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    stats = {"total": total, "ok": len(df_result), "failed": failed,
             "intraday_applied": applied}
    return df_result, stats


def filter_momentum(metrics_df, min_breakout=0.0, min_vol_ratio=1.2,
                    min_avg_vol=500, require_ma60=True, require_ma240=True):
    """依門檻過濾強勢突破股，依強度分數排序回傳。"""
    if metrics_df is None or metrics_df.empty:
        return metrics_df
    out = metrics_df[
        (metrics_df["突破幅度%"].fillna(-999) >= min_breakout)
        & (metrics_df["量比20/60"].fillna(0) >= min_vol_ratio)
        & (metrics_df["20日均量(張)"] >= min_avg_vol)
    ].copy()
    if require_ma60:
        out = out[out["站上季線"]]
    if require_ma240:
        out = out[out["站上年線"]]
    return out.sort_values("強度分數", ascending=False).reset_index(drop=True)


def industry_rotation(metrics_df, strong_df=None):
    """
    產業輪動彙總：各產業檔數、近20/60日報酬中位數、上漲家數比例
    （近20日報酬為正的比例）、強勢股檔數。依近60日中位數報酬排序。
    strong_df：filter_momentum 的結果（可為 None，強勢股檔數計 0）。
    """
    if metrics_df is None or metrics_df.empty:
        return pd.DataFrame()
    strong_counts = {}
    if strong_df is not None and not strong_df.empty:
        strong_counts = strong_df.groupby("產業").size().to_dict()
    rows = []
    for industry, group in metrics_df.groupby("產業"):
        rows.append({
            "產業": industry,
            "檔數": len(group),
            "近20日報酬中位數%": round(float(group["近20日報酬%"].median()), 1),
            "近60日報酬中位數%": round(float(group["近60日報酬%"].median()), 1),
            "上漲家數比例%": round(float((group["近20日報酬%"] > 0).mean() * 100), 0),
            "強勢股檔數": int(strong_counts.get(industry, 0)),
        })
    return (pd.DataFrame(rows)
            .sort_values("近60日報酬中位數%", ascending=False)
            .reset_index(drop=True))


def industry_low_level(metrics_df, industry, strong_df=None):
    """
    同產業位階低檔、還沒啟動的股票：五線譜位階在 TL 以下
    （偏離TL% < 0，含特價/偏低/合理下半）、近 60 日未突破
    （突破幅度% < 0）、且不在強勢股清單。依偏離TL% 由低到高排序
    （最便宜在前），回傳全部符合者（顯示筆數由介面決定）。
    與強勢掃描共用同一份全市場資料，盤中即時價模式同步適用。
    使用者主動選的產業照列（含金融保險業，不另排除金融股）。
    舊掃描結果缺偏離TL% 欄位時回傳空表（需重新掃描）。
    """
    if metrics_df is None or metrics_df.empty:
        return pd.DataFrame()
    if "偏離TL%" not in metrics_df.columns:
        return pd.DataFrame()
    out = metrics_df[
        (metrics_df["產業"] == industry)
        & (metrics_df["偏離TL%"].fillna(999) < 0)
        & (metrics_df["突破幅度%"].fillna(999) < 0)
    ].copy()
    if strong_df is not None and not strong_df.empty:
        strong_codes = set(strong_df["代號"].astype(str))
        out = out[~out["代號"].astype(str).isin(strong_codes)]
    return out.sort_values("偏離TL%").reset_index(drop=True)


# ==================================================
# 月K低檔長期盤整、尚未突破候選（突破前預兆）
# ==================================================
# 線型（使用者 2026-12-22 截圖）：月K早期高點大跌後，在低檔區間
# 盤整多年、月均線糾結走平，最後一根月K放量長紅突破上緣。
# 使用者澄清要的是「還沒出現最後一根起漲K之前」就抓到，故本篩選
# 找尚未突破、接近起漲的候選：盤整區間不含當月（當月是預兆K），
# 現價接近盤整上緣但未大幅突破（已大漲突破者排除，另有強勢掃描），
# 月均線糾結後短均線上彎/站上長均線、量能溫和放大、月K收紅。
# 與低基期篩選分開成獨立區塊：低基期看日K近N年位置/振幅與起漲
# 分數，本區塊看月K多年箱型與突破前預兆，條件與時間尺度不同，
# 併入目的選單會混淆快照條件，故獨立掃描（共用清單/即時價機制）。

def analyze_monthly_base_ticker(df, base_months=36, intraday=False):
    """
    對單檔日 K 彙總月K，計算低檔長期盤整、尚未突破候選指標。
    盤整區間 = 當月之前 base_months 個月（不含當月預兆K）；
    低檔 = 盤整上緣相對盤整前（最多往前 120 個月）高點的比值，
    越低代表從早期高點跌得越深、盤整位階越低。
    當月未走完（盤中/月中）時，月量以已過交易日比例估算全月量
    （量比僅供參考）；現價盤中為即時價（呼叫端已疊今日 bar）。
    資料不足（盤整前歷史 <12 個月）回傳 None。
    """
    if df is None or len(df) == 0:
        return None
    df = df.dropna(subset=["Close"]).sort_index()
    df = df[df["Close"] > 0]
    if len(df) < 500:
        return None
    daily_close = df["Close"].astype(float)
    price = float(daily_close.iloc[-1])
    avg_vol_20 = float(df["Volume"].astype(float).tail(20).mean()) / 1000

    monthly = df.resample("ME").agg(
        Open=("Open", "first"), High=("High", "max"),
        Low=("Low", "min"), Close=("Close", "last"),
        Volume=("Volume", "sum")).dropna(subset=["Close"])
    # 盤整前至少 12 個月判低檔，月均線需 24 個月
    if len(monthly) < base_months + 13:
        return None
    close = monthly["Close"].astype(float).values
    high = monthly["High"].astype(float).values
    low = monthly["Low"].astype(float).values
    vol = monthly["Volume"].astype(float).values
    opn = monthly["Open"].astype(float).values
    t = len(monthly) - 1

    base_close = close[t - base_months:t]
    base_high = float(high[t - base_months:t].max())
    base_low = float(low[t - base_months:t].min())
    amp_close = (float(base_close.max()) / float(base_close.min()) - 1) * 100
    amp_hl = (base_high / base_low - 1) * 100 if base_low > 0 else np.nan
    prior = high[max(0, t - base_months - 120):t - base_months]
    prior_peak = float(prior.max()) if len(prior) else np.nan
    low_ratio = base_high / prior_peak if prior_peak and prior_peak > 0 else np.nan
    dist_top = (price / base_high - 1) * 100 if base_high > 0 else np.nan
    prev_close = float(close[t - 1])
    month_gain = (price / prev_close - 1) * 100 if prev_close > 0 else np.nan

    # 月均線（6/12/24 月）與糾結度（上個月三線間距/股價）
    def _ma(n, idx):
        if idx + 1 < n:
            return np.nan
        return float(close[idx + 1 - n:idx + 1].mean())
    ma6, ma12, ma24 = _ma(6, t), _ma(12, t), _ma(24, t)
    ma6_prev = _ma(6, t - 1)
    mas_prev = np.array([_ma(6, t - 1), _ma(12, t - 1), _ma(24, t - 1)])
    spread = ((mas_prev.max() - mas_prev.min()) / prev_close * 100
              if not np.isnan(mas_prev).any() and prev_close > 0 else np.nan)
    ma_turn = bool(ma6 > ma6_prev and ma6 >= ma12 * 0.99)
    above_ma = bool(price > ma6 and price > ma12)
    # 當月量估算：已過交易日 / 約 21 個交易日（月中/盤中未走完）
    last_date = pd.Timestamp(df.index[-1])
    month_start = last_date.normalize().replace(day=1)
    elapsed_bd = max(int(np.busday_count(
        month_start.date(), (last_date + pd.Timedelta(days=1)).date())), 1)
    vol_est = vol[t] * min(21.0 / elapsed_bd, 3.0) if elapsed_bd < 21 else vol[t]
    avg_vol_12m = float(vol[t - 12:t].mean()) if t >= 12 else np.nan
    vol_ratio = vol_est / avg_vol_12m if avg_vol_12m and avg_vol_12m > 0 else np.nan
    red_near_high = bool(price > opn[t] and high[t] > 0
                         and price / high[t] >= 0.93)

    # 五線譜位階（最近 3 年視窗，與強勢掃描一致）
    window = df.tail(756)
    win_close = window["Close"].astype(float).values
    x_axis = np.arange(len(win_close), dtype=float)
    slope, intercept = np.polyfit(x_axis, win_close, 1)
    tl_last = float(slope * x_axis[-1] + intercept)
    tl_std = float(np.std(win_close - (slope * x_axis + intercept)))
    if tl_last > 0:
        tl_dev_pct = round((price - tl_last) / tl_last * 100, 1)
        if price > tl_last + 2 * tl_std:
            level = "🔴 天價"
        elif price > tl_last + tl_std:
            level = "🟠 偏高"
        elif price > tl_last - tl_std:
            level = "⚪ 合理"
        elif price > tl_last - 2 * tl_std:
            level = "🔵 偏低"
        else:
            level = "🟢 特價"
    else:
        tl_dev_pct, level = None, "—"

    # 預兆評分（0–100，透明加權，只當排序參考）：
    # 接近上緣 30（距上緣 -15%→0 分、0%→30 分，剛碰/微幅突破不扣）
    # + 低檔程度 15（上緣/前期高點 0.75→0 分、0.45→15 分）
    # + 盤整窄幅 15（收盤振幅 100%→0 分、40%→15 分）
    # + 均線糾結轉強 20（糾結度<=15% 給 10、短均線上彎站上長均線給 10）
    # + 量能溫和放大 10（量比 1.0→0 分、1.5→10 分，>2.5 視為已發動扣回半）
    # + 月K收紅近高點 10
    score = 0.0
    if not np.isnan(dist_top):
        score += 30 * min(max((dist_top + 15) / 15.0, 0), 1.0)
    if not np.isnan(low_ratio):
        score += 15 * min(max((0.75 - low_ratio) / 0.30, 0), 1.0)
    score += 15 * min(max((100 - amp_close) / 60.0, 0), 1.0)
    if not np.isnan(spread) and spread <= 15:
        score += 10
    if ma_turn and above_ma:
        score += 10
    if not np.isnan(vol_ratio):
        v = 10 * min(max((vol_ratio - 1.0) / 0.5, 0), 1.0)
        score += v / 2 if vol_ratio > 2.5 else v
    if red_near_high:
        score += 10

    signals = []
    if not np.isnan(dist_top):
        if dist_top > 2:
            signals.append(f"已突破盤整上緣 {dist_top:+.1f}%")
        elif dist_top >= 0:
            signals.append(f"剛碰/微幅突破盤整上緣 {dist_top:+.1f}%")
        elif dist_top >= -5:
            signals.append(f"接近盤整上緣 {dist_top:+.1f}%")
    if not np.isnan(spread) and spread <= 15:
        signals.append(f"月均線糾結（間距 {spread:.0f}%）")
    if ma_turn and above_ma:
        signals.append("短月均線上彎站上長均線")
    if not np.isnan(vol_ratio) and 1.2 <= vol_ratio <= 2.5:
        signals.append(f"月量溫和放大 {vol_ratio:.1f} 倍")
    if red_near_high:
        signals.append("月K收紅近高點")

    return {
        "現價": round(price, 2),
        "盤整區間": f"{base_low:.1f}–{base_high:.1f}",
        "盤整上緣": round(base_high, 2),
        "距盤整上緣%": round(dist_top, 1) if not np.isnan(dist_top) else None,
        "盤整振幅%": round(amp_close, 1),
        "盤整高低振幅%": round(amp_hl, 1) if not np.isnan(amp_hl) else None,
        "低檔比值": round(low_ratio, 2) if not np.isnan(low_ratio) else None,
        "當月漲幅%": round(month_gain, 1) if not np.isnan(month_gain) else None,
        "月量比": round(vol_ratio, 2) if not np.isnan(vol_ratio) else None,
        "均線糾結度%": round(spread, 1) if not np.isnan(spread) else None,
        "均線轉強": bool(ma_turn and above_ma),
        "月K收紅近高點": red_near_high,
        "20日均量(張)": int(round(avg_vol_20)),
        "預兆評分": int(round(score)),
        "五線譜位階": level,
        "偏離TL%": tl_dev_pct,
        "觸發訊號": "、".join(signals) if signals else "—",
        **_daily_trend_fields(df),
        "資料日期": last_date.strftime("%Y-%m-%d"),
    }


def monthly_base_metrics_from_histories(stock_list, histories, base_months=36,
                                        intraday_quotes=None):
    """月K盤整候選版：用已下載歷史（+可選盤中即時 bar）計算指標。"""
    rows = []
    failed = 0
    applied = 0
    for stock in stock_list:
        df = histories.get(stock["ticker"])
        if df is None:
            failed += 1
            continue
        intraday_applied = False
        if intraday_quotes:
            quote = intraday_quotes.get(str(stock["code"]))
            overlaid = overlay_intraday_bar(df, quote) if quote else None
            if overlaid is not None:
                df = overlaid
                applied += 1
                intraday_applied = True
        try:
            metrics = analyze_monthly_base_ticker(
                df, base_months=base_months, intraday=intraday_applied)
        except Exception:
            metrics = None
        if metrics is None:
            failed += 1
            continue
        rows.append({
            "代號": stock["code"], "名稱": stock["name"],
            "市場": stock["market"],
            "產業": industry_name(stock["industry"]),
            "產業代碼": stock["industry"], "ticker": stock["ticker"],
            "盤中即時價套用": intraday_applied,
            **metrics,
        })
    stats = {"total": len(stock_list), "ok": len(rows), "failed": failed,
             "intraday_applied": applied}
    return pd.DataFrame(rows), stats


def filter_monthly_base(metrics_df, max_amp=80.0, max_low_ratio=0.75,
                        dist_min=-10.0, dist_max=2.0, min_vol_ratio=1.2,
                        max_spread=15.0, min_score=0, min_avg_vol=500,
                        exclude_financial=True, require_ma_turn=True,
                        max_month_gain=20.0):
    """依門檻過濾月K低檔盤整、尚未突破候選，依預兆評分排序。
    已大幅突破（距上緣 > dist_max 或當月漲幅 > max_month_gain）排除。"""
    if metrics_df is None or metrics_df.empty:
        return metrics_df
    out = metrics_df[
        (metrics_df["盤整振幅%"].fillna(999) <= max_amp)
        & (metrics_df["低檔比值"].fillna(999) <= max_low_ratio)
        & (metrics_df["距盤整上緣%"].fillna(-999) >= dist_min)
        & (metrics_df["距盤整上緣%"].fillna(999) <= dist_max)
        & (metrics_df["月量比"].fillna(0) >= min_vol_ratio)
        & (metrics_df["均線糾結度%"].fillna(999) <= max_spread)
        & (metrics_df["預兆評分"] >= min_score)
        & (metrics_df["20日均量(張)"] >= min_avg_vol)
        & (metrics_df["當月漲幅%"].fillna(999) <= max_month_gain)
    ].copy()
    if exclude_financial:
        out = out[out["產業代碼"].astype(str) != FINANCIAL_INDUSTRY_CODE]
    if require_ma_turn:
        out = out[out["均線轉強"]]
    # 已起漲標示：距上緣超過預設上限 2% 或當月漲幅超過 20% 者，
    # 與尚未突破的起漲前候選分開（排序時候選在前、已突破在後）
    _dist = out["距盤整上緣%"].fillna(0)
    _gain = out["當月漲幅%"].fillna(0)
    out["突破狀態"] = [
        f"🚀 已突破 {d:+.1f}%" if (d > 2.0 or g > 20.0) else "尚未突破"
        for d, g in zip(_dist, _gain)
    ]
    out["_started"] = ((_dist > 2.0) | (_gain > 20.0)).astype(int)
    out = out.sort_values(
        ["_started", "預兆評分"], ascending=[True, False])
    return out.drop(columns=["_started"]).reset_index(drop=True)


# ---------- 股利 / 利空排除（官方 OpenAPI，失敗降級） ----------
TWSE_DIVIDEND_URL = "https://openapi.twse.com.tw/v1/opendata/t187ap45_L"
TPEX_DIVIDEND_URL = "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap39_O"
TWSE_YIELD_URL = "https://openapi.twse.com.tw/v1/exchangeReport/BWIBBU_ALL"
TPEX_YIELD_URL = "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_peratio_analysis"
TWSE_REVENUE_URL = "https://openapi.twse.com.tw/v1/opendata/t187ap05_L"
TPEX_REVENUE_URL = "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap05_O"
TWSE_PUNISH_URL = "https://openapi.twse.com.tw/v1/announcement/punish"
TPEX_DISPOSAL_URL = "https://www.tpex.org.tw/openapi/v1/tpex_disposal_information"
TWSE_ALTERED_URL = "https://openapi.twse.com.tw/v1/exchangeReport/TWT85U"
TPEX_CMODE_URL = "https://www.tpex.org.tw/openapi/v1/tpex_cmode"

REVENUE_DECLINE_LIMIT = -30.0  # 近一月營收年增 < -30% 視為重大利空



# 跌深反彈候選（v1.17.0 新增、v1.17.1 空結果修復、v1.17.2 曾跌破 TL-2SD）
# ==================================================
# 線型（使用者 2026-12-28 截圖 3706 神達）：日K五線譜（3.5 年）
# 斜率為正、原本在趨勢線上方一帶，短時間急跌跌破 TL-2SD，
# 之後反彈但仍在 TL-1SD 以下。與低基期篩選不同：低基期找
# 長期低檔盤整的便宜股（區間位置/振幅），本區塊找上升趨勢股
# 突然跌深（斜率為正 + 位階偏低 + 近120日大幅回檔），
# 基本面把關（配息/利空排除）沿用官方 OpenAPI 快照。
# 五線譜沿用既有定義：最近 882 個交易日（3.5 年，與主畫面回測
# 年數 3.5 一致）收盤價迴歸趨勢線 TL ±1、±2 標準差；
# 資料不足 882 日者用全部歷史（至少 500 日，約 2 年）計算，
# 不足 500 日不列入（介面有註明，非隱藏條件）。
OVERSOLD_WINDOW_DAYS = 882   # 3.5 年 × 252
OVERSOLD_MIN_DAYS = 500      # 約 2 年，斜率/位階才有意義
OVERSOLD_MIN_Z_DAYS = 120    # 「曾跌破 TL-2SD」回看天數


def _oversold_min_z_120(close_values):
    """近120日最低位階 z：每日 z 用當日自己的五線譜 TL/SD
    （882 日迴歸視窗，與現行位階同一套定義）計算，取近 120 個
    交易日（含當日）最小值。需 882+119=1,001 日歷史才有完整
    120 個 z，不足回傳 None（介面註明：開關開啟時排除）。
    盤中即時價已由呼叫端疊成今日 bar 後才進來，今日 z 用即時價
    與含今日 bar 的 TL/SD 計算，與現行位階口徑一致。"""
    c = np.asarray(close_values, dtype=float)
    w = OVERSOLD_WINDOW_DAYS
    k = OVERSOLD_MIN_Z_DAYS
    n = len(c)
    if n < w + k - 1:
        return None
    # 只算最後 k 個位置的滾動迴歸（累積和向量化，與逐日 polyfit 等價）
    ends = np.arange(n - k, n)          # 每個 z 的當日 index
    starts = ends - w + 1               # 迴歸視窗起點
    cs = np.concatenate([[0.0], np.cumsum(c)])
    cs2 = np.concatenate([[0.0], np.cumsum(c * c)])
    idx = np.arange(n, dtype=float)
    csi = np.concatenate([[0.0], np.cumsum(idx * c)])
    x = np.arange(w, dtype=float)
    mean_x = x.mean()
    var_x = ((x - mean_x) ** 2).mean()
    sum_c = cs[ends + 1] - cs[starts]
    sum_c2 = cs2[ends + 1] - cs2[starts]
    mean_c = sum_c / w
    var_c = sum_c2 / w - mean_c ** 2
    sum_xc = (csi[ends + 1] - csi[starts]) - starts * sum_c
    slope = (sum_xc / w - mean_x * mean_c) / var_x
    tl_last = mean_c + slope * (w - 1 - mean_x)
    resid_var = np.maximum(var_c - slope ** 2 * var_x, 0.0)
    sd = np.sqrt(resid_var)
    if np.any(sd <= 0) or np.any(tl_last <= 0):
        return None
    z_series = (c[ends] - tl_last) / sd
    return float(np.min(z_series))


def analyze_oversold_ticker(df, intraday=False):
    """
    對單檔日 K 計算跌深反彈候選指標。
    - 斜率年化% = 迴歸斜率（元/日）× 252 ÷ TL × 100
    - 位階 z =（現價 - TL）÷ 標準差；z <= -1 即 TL-1SD 以下
    - 近120日最低z = 近120日每日 z（當日自己的 TL/SD）最小值，
      <= -2 表示近120日曾跌破 TL-2SD；歷史不足 1,001 日為 None
    - 近120日最大回檔% = min（Low_t ÷ max(High_{t-119..t}) - 1），
      t 在最近 120 個交易日內；跌深低點為該最小值當日 Low
    - 距低點反彈% = 現價 ÷ 跌深低點 - 1
    - 跌深分數（0–100，只當排序參考）：位階深度 30（z -0.5→0、
      -2.5→30）+ 回檔幅度 25（15%→0、50%→25）+ 斜率強度 20
      （年化 0%→0、20%→20）+ 反彈跡象 15（0%→0、20%→15 封頂）
      + 量能/RSI 10（量比>=1.2 得 5、>=1.0 得 3；RSI 30–60 得 5、
      <30 得 2、60–70 得 3、>70 得 0）
    資料不足 500 日回傳 None。
    """
    if df is None or len(df) == 0:
        return None
    df = df.dropna(subset=["Close"]).sort_index()
    df = df[df["Close"] > 0]
    if len(df) < OVERSOLD_MIN_DAYS:
        return None

    close = df["Close"].astype(float)
    price = float(close.iloc[-1])
    volume = df["Volume"].astype(float)
    avg_vol_20 = float(volume.tail(20).mean()) / 1000
    avg_vol_60 = float(volume.tail(60).mean()) / 1000
    vol_ratio = (avg_vol_20 / avg_vol_60) if avg_vol_60 > 0 else np.nan

    # 五線譜（與主畫面/低基期/強勢同一迴歸定義，視窗 3.5 年）
    window = df.tail(OVERSOLD_WINDOW_DAYS)
    win_close = window["Close"].astype(float).values
    x_axis = np.arange(len(win_close), dtype=float)
    slope, intercept = np.polyfit(x_axis, win_close, 1)
    tl_line = slope * x_axis + intercept
    tl_last = float(tl_line[-1])
    tl_std = float(np.std(win_close - tl_line))
    if tl_last <= 0 or tl_std <= 0:
        return None
    slope_ann_pct = slope * 252 / tl_last * 100
    z_score = (price - tl_last) / tl_std
    tl_dev_pct = (price / tl_last - 1) * 100
    if price > tl_last + 2 * tl_std:
        level, level_rank = "🔴 天價", 5
    elif price > tl_last + tl_std:
        level, level_rank = "🟠 偏高", 4
    elif price > tl_last:
        level, level_rank = "⚪ 合理", 3
    elif price > tl_last - tl_std:
        level, level_rank = "⚪ 合理", 2
    elif price > tl_last - 2 * tl_std:
        level, level_rank = "🔵 偏低", 1
    else:
        level, level_rank = "🟢 特價", 0

    # 近120日最大回檔與跌深低點（定義見 docstring）
    high = df["High"].astype(float).fillna(close)
    low = df["Low"].astype(float).fillna(close)
    roll_max_high = high.rolling(120).max()
    dd_series = (low / roll_max_high - 1).tail(120)
    trough_date = dd_series.idxmin()
    max_dd_pct = float(dd_series.min()) * 100
    trough_low = float(low.loc[trough_date])
    rebound_pct = (price / trough_low - 1) * 100 if trough_low > 0 else np.nan
    high_120 = float(high.tail(120).max())
    dist_high_120 = (price / high_120 - 1) * 100 if high_120 > 0 else np.nan
    trough_days_ago = int((df.index[-1] - trough_date).days)

    rsi14 = float(_calc_rsi(close, 14).iloc[-1])
    ma20 = float(close.rolling(20).mean().iloc[-1])

    def _clamp01(v):
        return min(max(v, 0.0), 1.0)

    score = (
        30 * _clamp01((-z_score - 0.5) / 2.0)
        + 25 * _clamp01((-max_dd_pct - 15) / 35)
        + 20 * _clamp01(slope_ann_pct / 20)
        + 15 * _clamp01((rebound_pct if not np.isnan(rebound_pct) else 0) / 20)
    )
    if not np.isnan(vol_ratio):
        score += 5 if vol_ratio >= 1.2 else (3 if vol_ratio >= 1.0 else 0)
    if 30 <= rsi14 <= 60:
        score += 5
    elif rsi14 < 30:
        score += 2
    elif rsi14 <= 70:
        score += 3

    signals = []
    if slope_ann_pct > 0:
        signals.append(f"斜率為正（年化 {slope_ann_pct:+.0f}%）")
    if z_score <= -2:
        signals.append("跌破TL-2SD（特價區）")
    elif z_score <= -1:
        signals.append("位階偏低（TL-1SD以下）")
    if max_dd_pct <= -25:
        signals.append(f"近120日回檔 {max_dd_pct:.0f}%")
    if not np.isnan(rebound_pct) and rebound_pct >= 10:
        signals.append(f"已自低點反彈 {rebound_pct:.0f}%")
    elif not np.isnan(rebound_pct) and rebound_pct <= 5:
        signals.append("仍在跌深低點附近")
    if price > ma20:
        signals.append("站上月線")
    if rsi14 < 30:
        signals.append(f"RSI {rsi14:.0f}（超賣）")
    if not np.isnan(vol_ratio) and vol_ratio >= 1.2:
        signals.append(f"量增 {vol_ratio:.1f} 倍")
    if intraday:
        signals.append("盤中即時價")

    return {
        "現價": round(price, 2),
        "五線譜位階": level,
        "位階序": level_rank,
        "偏離TL%": round(tl_dev_pct, 1),
        "位階z": round(float(z_score), 2),
        "近120日最低z": (lambda v: round(v, 2) if v is not None else None)(
            _oversold_min_z_120(close.values)),
        "斜率年化%": round(float(slope_ann_pct), 1),
        "TL": round(tl_last, 2),
        "近120日最大回檔%": round(max_dd_pct, 1),
        "距近120日高點%": (round(dist_high_120, 1)
                            if not np.isnan(dist_high_120) else None),
        "跌深低點": round(trough_low, 2),
        "跌深低點日期": pd.Timestamp(trough_date).strftime("%Y-%m-%d"),
        "低點距今(日)": trough_days_ago,
        "距低點反彈%": (round(float(rebound_pct), 1)
                         if not np.isnan(rebound_pct) else None),
        "量比20/60": round(vol_ratio, 2) if not np.isnan(vol_ratio) else None,
        "20日均量(張)": int(round(avg_vol_20)),
        "跌深分數": int(round(min(score, 100))),
        "觸發訊號": "、".join(signals) if signals else "—",
        **_daily_trend_fields(df),
        "資料日期": pd.Timestamp(df.index[-1]).strftime("%Y-%m-%d"),
    }


def oversold_metrics_from_histories(stock_list, histories,
                                    intraday_quotes=None):
    """跌深反彈版：用已下載歷史（+可選盤中即時 bar）計算指標。
    與強勢突破/低基期 N=3 共用同一份歷史快取（3 年下載含緩衝
    約 1,050 日，足夠 882 日五線譜視窗），不另抓一套。"""
    rows = []
    failed = 0
    applied = 0
    for stock in stock_list:
        df = histories.get(stock["ticker"])
        if df is None:
            failed += 1
            continue
        intraday_applied = False
        if intraday_quotes:
            quote = intraday_quotes.get(str(stock["code"]))
            overlaid = overlay_intraday_bar(df, quote) if quote else None
            if overlaid is not None:
                df = overlaid
                applied += 1
                intraday_applied = True
        try:
            metrics = analyze_oversold_ticker(df, intraday=intraday_applied)
        except Exception:
            metrics = None
        if metrics is None:
            failed += 1
            continue
        rows.append({
            "代號": stock["code"], "名稱": stock["name"],
            "市場": stock["market"],
            "產業": industry_name(stock["industry"]),
            "產業代碼": stock["industry"], "ticker": stock["ticker"],
            "盤中即時價套用": intraday_applied,
            **metrics,
        })
    stats = {"total": len(stock_list), "ok": len(rows), "failed": failed,
             "intraday_applied": applied}
    return pd.DataFrame(rows), stats


def filter_oversold(metrics_df, min_slope_ann=0.0, max_z=-1.0,
                    min_drawdown=25.0, rebound_min=0.0, rebound_max=100.0,
                    min_avg_vol=500, exclude_financial=True,
                    dividend_info=None, require_dividend=False,
                    min_yield=0.0, risk_codes=None,
                    exclude_risk=False, require_below_2sd=False):
    """依門檻過濾跌深反彈候選，依跌深分數排序。
    min_drawdown 為回檔幅度下限（正值，25 表示回檔至少 -25%）。
    require_below_2sd=True 時要求近120日最低z <= -2（近120日曾
    跌破 TL-2SD）；歷史不足算不出最低z 者，現位階z <= -2（現價
    已在 TL-2SD 以下）視為曾跌破放行，現 z > -2 者排除
    （介面有註明）。
    dividend_info/risk_codes 為官方快照（呼叫端抓取、失敗傳 None
    降級不擋）；殖利率欄由呼叫端先算好放入 metrics_df。
    所有條件都對應介面可見控制，沒有隱藏排除。"""
    if metrics_df is None or metrics_df.empty:
        return metrics_df
    out = metrics_df[
        (metrics_df["斜率年化%"].fillna(-999) >= min_slope_ann)
        & (metrics_df["位階z"].fillna(999) <= max_z)
        & (metrics_df["近120日最大回檔%"].fillna(0) <= -abs(min_drawdown))
        & (metrics_df["距低點反彈%"].fillna(-999) >= rebound_min)
        & (metrics_df["距低點反彈%"].fillna(999) <= rebound_max)
        & (metrics_df["20日均量(張)"] >= min_avg_vol)
    ].copy()
    if require_below_2sd:
        # 舊版掃描資料可能沒有此欄，缺欄視同算不出最低z（排除，
        # 介面提示重新掃描），不要 KeyError
        _min_z = (out["近120日最低z"] if "近120日最低z" in out.columns
                  else pd.Series(np.nan, index=out.index))
        # 最低z缺失（歷史不足）但現位階z <= -2 者，現價已在
        # TL-2SD 以下，視為曾跌破放行（如短歷史股）；缺失且現
        # z > -2 者排除
        out = out[(_min_z.fillna(999) <= -2)
                  | (_min_z.isna() & (out["位階z"].fillna(999) <= -2))]
    if exclude_financial:
        out = out[out["產業代碼"].astype(str) != FINANCIAL_INDUSTRY_CODE]
    if require_dividend and dividend_info is not None:
        # 用 isin 而非 Series.map：out 為空時 map 會回傳空 DataFrame
        # 而非布林 Series，導致後續欄位存取 KeyError（0 檔結果時觸發）
        _div_codes = {str(c) for c, v in dividend_info.items()
                      if v.get("has_dividend", False)}
        out = out[out["代號"].astype(str).isin(_div_codes)]
    if min_yield > 0 and "殖利率%" in out.columns:
        out = out[out["殖利率%"].fillna(-999) >= min_yield]
    if exclude_risk and risk_codes:
        out = out[~out["代號"].astype(str).isin(set(risk_codes))]
    return out.sort_values("跌深分數", ascending=False).reset_index(drop=True)


# ==================================================
# 🔺 K線強訊號（v1.18.0 同步；v1.18.1 一次掃描算三週期同步）
# 沿用主畫面三角形訊號定義（與主畫面 get_stock_data 同一套公式，
# 不自創）：買進三觸發（剛站上快線紅K／MACD金叉／KD低檔金叉
# KK前根<20）、賣出鏡像；分數 0-7（均線排列3＋快線斜率連2根1
# ＋MACD交叉1＋KD交叉1＋長紅/長黑K 1），弱0-2/中3-4/強5-7。
# MA 日10/20/60、週13/26/52、月6/12/24；週W-FRI、月ME
# （label/closed=right，與主畫面 resample 一致）。
# 回測（2026-12-31，排除金融股、測試段>2021）：月強買判斷力
# 最佳、週強買偏慢、週強賣為賣出側唯一有用、日強買短線反向，
# 定位為訊號觀察清單。週/月未收完的最新一根標「形成中」，
# 回測用的是已確認K棒，形成中訊號未經驗證。不寫快照。
# ==================================================
SIGNAL_MA_PARAMS = {"日": (10, 20, 60), "週": (13, 26, 52),
                    "月": (6, 12, 24)}
SIGNAL_MAX_BARS_AGO = 9  # 掃描保留最近10根內的強訊號，新鮮度再過濾


def compute_kline_signals(df_daily, time_frame):
    """日K -> 指定週期K棒 + 三角形訊號/分數/觸發原因。

    公式與 app.py get_stock_data 逐項一致（MA、KK/KD ewm com=2、
    MACD 12/26/9、買賣觸發與 0-7 分評分），同代號同週期同歷史
    長度時與主畫面訊號一致。回傳 DataFrame（index 為K棒標籤日：
    日=交易日、週=週五、月=月底），欄位含 buy_signal/sell_signal/
    buy_score/sell_score/buy_triggers/sell_triggers。
    """
    if df_daily is None or len(df_daily) == 0:
        return None
    df = df_daily.dropna(subset=["Close"]).sort_index()
    df = df[df["Close"] > 0]
    if len(df) < 80:
        return None
    cols = [c for c in ("Open", "High", "Low", "Close", "Volume")
            if c in df.columns]
    df = df[cols].astype(float)
    if time_frame == "週":
        df = df.resample("W-FRI", label="right", closed="right").agg({
            "Open": "first", "High": "max", "Low": "min",
            "Close": "last", "Volume": "sum"}).dropna()
    elif time_frame == "月":
        df = df.resample("ME", label="right", closed="right").agg({
            "Open": "first", "High": "max", "Low": "min",
            "Close": "last", "Volume": "sum"}).dropna()
    if len(df) < 30:
        return None
    fast_ma, slow_ma, trend_ma = SIGNAL_MA_PARAMS[time_frame]
    for p in {fast_ma, slow_ma, trend_ma}:
        df[f"MA{p}"] = df["Close"].rolling(window=p).mean()
        df[f"MA{p}_slope"] = df[f"MA{p}"].diff()
    klow_9 = df["Low"].rolling(9).min()
    khigh_9 = df["High"].rolling(9).max()
    krsv = 100 * (df["Close"] - klow_9) / (khigh_9 - klow_9)
    df["KK"] = krsv.ewm(com=2).mean()
    df["KD"] = df["KK"].ewm(com=2).mean()
    exp1 = df["Close"].ewm(span=12, adjust=False).mean()
    exp2 = df["Close"].ewm(span=26, adjust=False).mean()
    df["M-MACD"] = exp1 - exp2
    df["M-Signal"] = df["M-MACD"].ewm(span=9, adjust=False).mean()

    buy_fast = (
        (df["Close"] > df[f"MA{trend_ma}"])
        & (df["Close"] > df[f"MA{fast_ma}"])
        & (df["Close"].shift(1) <= df[f"MA{fast_ma}"].shift(1))
        & (df["Close"] > df[f"MA{slow_ma}"])
        & (df[f"MA{fast_ma}_slope"] > 0)
        & (df[f"MA{fast_ma}_slope"].shift(1) > 0)
        & (df[f"MA{slow_ma}_slope"] > 0)
        & (df["Close"] > df["Open"])
        & (df["Close"].shift(1) < df["Open"].shift(1)))
    buy_macd = ((df["M-MACD"] > df["M-Signal"])
                & (df["M-MACD"].shift(1) <= df["M-Signal"].shift(1)))
    buy_kd = ((df["KK"] > df["KD"])
              & (df["KK"].shift(1) <= df["KD"].shift(1))
              & (df["KK"].shift(1) < 20))
    sell_fast = (
        (df["Close"] < df[f"MA{trend_ma}"])
        & (df["Close"] < df[f"MA{fast_ma}"])
        & (df["Close"].shift(1) >= df[f"MA{fast_ma}"].shift(1))
        & (df["Close"] < df[f"MA{slow_ma}"])
        & (df[f"MA{fast_ma}_slope"] < 0)
        & (df[f"MA{fast_ma}_slope"].shift(1) < 0)
        & (df[f"MA{slow_ma}_slope"] < 0)
        & (df["Close"] < df["Open"])
        & (df["Close"].shift(1) > df["Open"].shift(1)))
    sell_macd = ((df["M-MACD"] < df["M-Signal"])
                 & (df["M-MACD"].shift(1) >= df["M-Signal"].shift(1)))
    sell_kd = ((df["KK"] < df["KD"])
               & (df["KK"].shift(1) >= df["KD"].shift(1))
               & (df["KK"].shift(1) > 60))
    df["buy_signal"] = buy_fast | buy_macd | buy_kd
    df["sell_signal"] = sell_fast | sell_macd | sell_kd

    def _reasons(parts, labels):
        # 只算最近 SIGNAL_MAX_BARS_AGO+1 根的觸發原因（掃描只用
        # 最近10根），其餘留空，避免全市場逐根 Python 迴圈拖慢
        out = [""] * len(df)
        tail = SIGNAL_MAX_BARS_AGO + 1
        for i, flags in enumerate(zip(
                *[p.fillna(False).values[-tail:] for p in parts])):
            out[len(df) - tail + i] = "、".join(
                label for flag, label in zip(flags, labels) if flag)
        return out

    df["buy_triggers"] = _reasons(
        (buy_fast, buy_macd, buy_kd),
        ("剛站上快線紅K", "MACD金叉", "KD低檔金叉"))
    df["sell_triggers"] = _reasons(
        (sell_fast, sell_macd, sell_kd),
        ("剛跌破快線黑K", "MACD死叉", "KD高檔死叉"))

    df["buy_score"] = 0
    df.loc[(df["Close"] > df[f"MA{trend_ma}"])
           & (df[f"MA{fast_ma}"] > df[f"MA{slow_ma}"])
           & (df[f"MA{slow_ma}"] > df[f"MA{trend_ma}"]), "buy_score"] += 3
    df.loc[(df[f"MA{fast_ma}_slope"] > 0)
           & (df[f"MA{fast_ma}_slope"].shift(1) > 0), "buy_score"] += 1
    df.loc[buy_macd, "buy_score"] += 1
    df.loc[(df["KK"] > df["KD"])
           & (df["KK"].shift(1) <= df["KD"].shift(1)), "buy_score"] += 1
    df.loc[(df["Close"] > df["Open"])
           & ((df["Close"] - df["Open"])
              > 0.5 * (df["High"] - df["Low"])), "buy_score"] += 1

    df["sell_score"] = 0
    df.loc[(df["Close"] < df[f"MA{trend_ma}"])
           & (df[f"MA{fast_ma}"] < df[f"MA{slow_ma}"])
           & (df[f"MA{slow_ma}"] < df[f"MA{trend_ma}"]), "sell_score"] += 3
    df.loc[(df[f"MA{fast_ma}_slope"] < 0)
           & (df[f"MA{fast_ma}_slope"].shift(1) < 0), "sell_score"] += 1
    df.loc[sell_macd, "sell_score"] += 1
    df.loc[(df["KK"] < df["KD"])
           & (df["KK"].shift(1) >= df["KD"].shift(1)), "sell_score"] += 1
    df.loc[(df["Close"] < df["Open"])
           & ((df["Open"] - df["Close"])
              > 0.5 * (df["High"] - df["Low"])), "sell_score"] += 1
    return df


def _signal_bar_status(time_frame, bar_label, data_date, intraday):
    """最新一根K棒是形成中還是已確認。

    日K：盤中即時價疊加的今日bar為形成中，收盤掃描為已確認。
    週/月K：資料日期未到K棒標籤日（週五/月底）代表週期未收完
    （含週五休市、資料停在週四的情形，與研究名單口徑一致）；
    盤中疊加今日bar時同理。較舊的K棒一律已確認（呼叫端處理）。
    """
    if time_frame == "日":
        return "形成中（未收完，可能消失）" if intraday else "已確認"
    if pd.Timestamp(data_date).normalize() < pd.Timestamp(bar_label).normalize():
        return "形成中（未收完，可能消失）"
    return "已確認"


def _signal_daily_base(df):
    """單檔日K前處理 + 判讀卡共用欄位（與週期無關，只算一次）。

    回傳 (daily, base, data_date)，資料不足回 (None, None, None)。
    base 含現價/均量/五線譜位階與 _daily_trend_fields。
    """
    if df is None or len(df) == 0:
        return None, None, None
    daily = df.dropna(subset=["Close"]).sort_index()
    daily = daily[daily["Close"] > 0]
    if len(daily) < 80:
        return None, None, None
    # 只需約 6 年（月K約 72 根暖機）；更長歷史修剪加速全市場計算，
    # MACD/KD ewm 暖機差異可忽略
    daily = daily.tail(1750)
    data_date = pd.Timestamp(daily.index[-1]).strftime("%Y-%m-%d")
    close = daily["Close"].astype(float)
    price = float(close.iloc[-1])
    avg_vol_20 = (float(daily["Volume"].astype(float).tail(20).mean()) / 1000
                  if "Volume" in daily.columns else 0.0)
    # 五線譜位階（日K 882 日視窗，與跌深反彈同一套；歷史不足不給）
    dev_tl, level = None, "—"
    win = close.tail(882).values
    if len(win) >= 500:
        x_axis = np.arange(len(win), dtype=float)
        slope, intercept = np.polyfit(x_axis, win, 1)
        tl_line = slope * x_axis + intercept
        tl_last, tl_std = float(tl_line[-1]), float(np.std(win - tl_line))
        if tl_last > 0:
            dev_tl = round((price - tl_last) / tl_last * 100, 1)
            if price > tl_last + 2 * tl_std:
                level = "🔴 天價"
            elif price > tl_last + tl_std:
                level = "🟠 偏高"
            elif price > tl_last - tl_std:
                level = "⚪ 合理"
            elif price > tl_last - 2 * tl_std:
                level = "🔵 偏低"
            else:
                level = "🟢 特價"
    base = {
        "現價": round(price, 2),
        "20日均量(張)": int(round(avg_vol_20)),
        "五線譜位階": level,
        "偏離TL%": dev_tl,
        "資料日期": data_date,
        **_daily_trend_fields(daily),
    }
    return daily, base, data_date


def _signal_rows_for_time_frame(daily, base, data_date, time_frame,
                                intraday=False,
                                max_bars_ago=SIGNAL_MAX_BARS_AGO):
    """單檔單週期強訊號列；該週期K棒不足回 None（與 v1.18.0 相同）。"""
    bars = compute_kline_signals(daily, time_frame)
    if bars is None or len(bars) == 0:
        return None
    rows = []
    n_bars = len(bars)
    for bars_ago in range(0, min(max_bars_ago, n_bars - 1) + 1):
        bar = bars.iloc[n_bars - 1 - bars_ago]
        bar_label = bars.index[n_bars - 1 - bars_ago]
        status = (_signal_bar_status(time_frame, bar_label, data_date,
                                     intraday)
                  if bars_ago == 0 else "已確認")
        for direction, sig_col, score_col, trig_col in (
                ("強買進", "buy_signal", "buy_score", "buy_triggers"),
                ("強賣出", "sell_signal", "sell_score", "sell_triggers")):
            if bool(bar[sig_col]) and int(bar[score_col]) >= 5:
                rows.append({
                    **base,
                    "週期": time_frame,
                    "方向": direction,
                    "分數": int(bar[score_col]),
                    "觸發原因": str(bar[trig_col]),
                    "觸發訊號": f"{time_frame}K{direction}"
                                f"（{bar[trig_col]}）",
                    "幾根前": bars_ago,
                    "訊號日期": pd.Timestamp(bar_label).strftime("%Y-%m-%d"),
                    "狀態": status,
                })
    return rows


def analyze_signal_ticker(df, time_frame, intraday=False,
                          max_bars_ago=SIGNAL_MAX_BARS_AGO):
    """單檔強訊號列（最近 max_bars_ago+1 根內的強買/強賣，分數>=5）。

    回傳 (rows, data_date)：rows 為 dict list（可能 0 列），
    data_date 為日K最後一根日期字串（資料不足回 (None, None)）。
    判讀卡共用欄位（MA20/60/240、RSI14、MACD柱、前60日高點等）
    以日K計算，與強勢/月K metrics 同定義。
    """
    daily, base, data_date = _signal_daily_base(df)
    if daily is None:
        return None, None
    rows = _signal_rows_for_time_frame(
        daily, base, data_date, time_frame, intraday=intraday,
        max_bars_ago=max_bars_ago)
    if rows is None:
        return None, None
    return rows, data_date


def analyze_signal_ticker_all_time_frames(
        df, intraday=False, max_bars_ago=SIGNAL_MAX_BARS_AGO):
    """單檔日/週/月三週期強訊號列（v1.18.1：一次掃描算三週期，
    切換週期不用重新掃描）。共用同一份日K與判讀卡欄位，只算一次。

    回傳 (rows, data_date, ok_time_frames)：rows 含三週期列（以
    「週期」欄區分）；ok_time_frames 為該檔K棒足夠、可判讀的週期
    set（週/月歷史不足者不在內，該週期無列）。日K資料不足
    （<80 交易日）回 (None, None, set())。
    """
    daily, base, data_date = _signal_daily_base(df)
    if daily is None:
        return None, None, set()
    rows, ok_time_frames = [], set()
    for time_frame in SIGNAL_MA_PARAMS:
        tf_rows = _signal_rows_for_time_frame(
            daily, base, data_date, time_frame, intraday=intraday,
            max_bars_ago=max_bars_ago)
        if tf_rows is None:
            continue
        ok_time_frames.add(time_frame)
        rows.extend(tf_rows)
    return rows, data_date, ok_time_frames


def signal_metrics_from_histories(stock_list, histories, time_frame=None,
                                  intraday_quotes=None):
    """K線強訊號版：用已下載歷史（+可選盤中即時 bar）計算強訊號列。

    time_frame=None（v1.18.1 預設）：一次同時算日/週/月三週期，
    列以「週期」欄區分，切換週期即時過濾不用重新掃描；stats 另含
    by_time_frame（各週期 ok/failed，週/月K棒不足者該週期計 failed）。
    指定 time_frame 時行為與 v1.18.0 相同（只算該週期）。

    資料新鮮度：以全體成功檔的資料日期眾數為基準日，落後基準日
    的檔（Yahoo 單檔未更新）不列入結果、計入 stats["lagging"]，
    名單為下限、介面註明（12/30 大成誤報教訓：不把落後資料當
    今日訊號）。領先基準日者（少數已更新）照常列入。
    回傳 (訊號列 DataFrame, stats)。
    """
    per_stock = []
    failed = 0
    applied = 0
    ok = 0
    by_time_frame = {tf: {"ok": 0, "failed": 0}
                     for tf in SIGNAL_MA_PARAMS}
    for stock in stock_list:
        df = histories.get(stock["ticker"])
        if df is None:
            failed += 1
            continue
        intraday_applied = False
        if intraday_quotes:
            quote = intraday_quotes.get(str(stock["code"]))
            overlaid = overlay_intraday_bar(df, quote) if quote else None
            if overlaid is not None:
                df = overlaid
                applied += 1
                intraday_applied = True
        try:
            if time_frame is None:
                rows, data_date, ok_tfs = (
                    analyze_signal_ticker_all_time_frames(
                        df, intraday=intraday_applied))
            else:
                rows, data_date = analyze_signal_ticker(
                    df, time_frame, intraday=intraday_applied)
                ok_tfs = {time_frame} if rows is not None else set()
        except Exception:
            rows, data_date, ok_tfs = None, None, set()
        if rows is None:
            failed += 1
            continue
        ok += 1
        for tf in ok_tfs:
            by_time_frame[tf]["ok"] += 1
        per_stock.append((stock, rows, data_date, intraday_applied))
    for tf in by_time_frame:
        by_time_frame[tf]["failed"] = len(stock_list) - by_time_frame[tf]["ok"]
    stats = {"total": len(stock_list), "ok": ok, "failed": failed,
             "intraday_applied": applied, "lagging": 0,
             "data_date": None, "by_time_frame": by_time_frame}
    if not per_stock:
        return pd.DataFrame(), stats
    dates = pd.Series([d for _, _, d, _ in per_stock])
    reference = dates.mode().max()  # 眾數，平手取最新
    stats["data_date"] = reference
    out_rows = []
    for stock, rows, data_date, intraday_applied in per_stock:
        if data_date < reference:
            stats["lagging"] += 1
            continue
        for row in rows:
            out_rows.append({
                "代號": stock["code"], "名稱": stock["name"],
                "市場": stock["market"],
                "產業": industry_name(stock["industry"]),
                "產業代碼": stock["industry"], "ticker": stock["ticker"],
                "盤中即時價套用": intraday_applied,
                **row,
            })
    return pd.DataFrame(out_rows), stats


def filter_strong_signals(metrics_df, direction="強買進", min_score=5,
                          max_bars=1, exclude_financial=True,
                          min_avg_vol=500, only_confirmed=False,
                          time_frame=None):
    """依開關過濾強訊號列：週期/方向/最低分數/新鮮度（最近 max_bars 根，
    含最新一根）/排除金融股/20日均量下限/只看已確認。
    依分數高、幾根前小、均量大排序。空結果回傳空 DataFrame 不報錯。
    所有條件都對應介面可見控制，沒有隱藏排除。"""
    if metrics_df is None or metrics_df.empty:
        return pd.DataFrame(columns=list(metrics_df.columns)
                            if metrics_df is not None else [])
    out = metrics_df
    if time_frame is not None and "週期" in out.columns:
        out = out[out["週期"] == time_frame]
    out = out[out["分數"] >= int(min_score)]
    if direction in ("強買進", "強賣出"):
        out = out[out["方向"] == direction]
    out = out[out["幾根前"] < int(max_bars)]
    if exclude_financial:
        out = out[out["產業代碼"].astype(str) != FINANCIAL_INDUSTRY_CODE]
    out = out[out["20日均量(張)"] >= int(min_avg_vol)]
    if only_confirmed:
        out = out[out["狀態"] == "已確認"]
    return out.sort_values(
        ["分數", "幾根前", "20日均量(張)"],
        ascending=[False, True, False]).reset_index(drop=True)


# ---------- 股利 / 利空排除（官方 OpenAPI，失敗降級） ----------
TWSE_DIVIDEND_URL = "https://openapi.twse.com.tw/v1/opendata/t187ap45_L"
TPEX_DIVIDEND_URL = "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap39_O"
TWSE_YIELD_URL = "https://openapi.twse.com.tw/v1/exchangeReport/BWIBBU_ALL"
TPEX_YIELD_URL = "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_peratio_analysis"
TWSE_REVENUE_URL = "https://openapi.twse.com.tw/v1/opendata/t187ap05_L"
TPEX_REVENUE_URL = "https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap05_O"
TWSE_PUNISH_URL = "https://openapi.twse.com.tw/v1/announcement/punish"
TPEX_DISPOSAL_URL = "https://www.tpex.org.tw/openapi/v1/tpex_disposal_information"
TWSE_ALTERED_URL = "https://openapi.twse.com.tw/v1/exchangeReport/TWT85U"
TPEX_CMODE_URL = "https://www.tpex.org.tw/openapi/v1/tpex_cmode"

REVENUE_DECLINE_LIMIT = -30.0  # 近一月營收年增 < -30% 視為重大利空

def _to_float(v):
    try:
        return float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return 0.0


def _sum_fields(row, fields):
    return sum(_to_float(row.get(f)) for f in fields)


def fetch_dividend_info():
    """
    配息資訊：{code: {"cash": 現金股利元/股, "stock": 股票股利元/股,
    "yield_pct": 官方殖利率% 或 None, "has_dividend": bool}}。
    上市：t187ap45_L 最新決議快照（現金+股票股利）+ BWIBBU_ALL 殖利率；
    上櫃：tpex_mainboard_peratio_analysis（每股股利+殖利率，t187ap39_O
    股利檔僅更新至 110 年不採用，僅作 peratio 失敗時備援）。
    回傳 (info, ok)：ok=False 表示全部抓不到（呼叫端降級不擋篩選）。
    """
    info = {}
    ok = False

    def put(code, cash, stock, yield_pct=None):
        if not code:
            return
        cur = info.setdefault(code, {"cash": 0.0, "stock": 0.0,
                                     "yield_pct": None, "has_dividend": False})
        cur["cash"] = round(cur["cash"] + cash, 4)
        cur["stock"] = round(cur["stock"] + stock, 4)
        if yield_pct is not None:
            cur["yield_pct"] = yield_pct
        cur["has_dividend"] = cur["cash"] + cur["stock"] > 0

    # 三個主要端點平行抓取，仍依原順序套用（上市股利→上市殖利率→
    # 上櫃殖利率），ok 語意與循序版相同：任一來源成功即 True
    (twse_div_rows, twse_div_ok), (twse_yield_rows, twse_yield_ok), \
        (tpex_yield_rows, tpex_yield_ok) = _fetch_json_parallel(
            [TWSE_DIVIDEND_URL, TWSE_YIELD_URL, TPEX_YIELD_URL])
    if twse_div_ok:
        for row in twse_div_rows:
            put(
                str(row.get("公司代號", "")).strip(),
                _sum_fields(row, [
                    "股東配發-盈餘分配之現金股利(元/股)",
                    "股東配發-法定盈餘公積發放之現金(元/股)",
                    "股東配發-資本公積發放之現金(元/股)",
                ]),
                _sum_fields(row, [
                    "股東配發-盈餘轉增資配股(元/股)",
                    "股東配發-法定盈餘公積轉增資配股(元/股)",
                    "股東配發-資本公積轉增資配股(元/股)",
                ]),
            )
        ok = True
    if twse_yield_ok:
        for row in twse_yield_rows:
            code = str(row.get("Code", "")).strip()
            if code in info:
                info[code]["yield_pct"] = _to_float(row.get("DividendYield"))
        ok = True
    if tpex_yield_ok:
        for row in tpex_yield_rows:
            put(
                str(row.get("SecuritiesCompanyCode", "")).strip(),
                _to_float(row.get("DividendPerShare")),
                0.0,
                _to_float(row.get("YieldRatio")),
            )
        ok = True
    else:
        # 備援：上櫃股利彙總（資料較舊，取每檔最新股利年度）
        try:
            latest = {}
            for row in _fetch_json(TPEX_DIVIDEND_URL):
                code = str(row.get("公司代號", "")).strip()
                year = str(row.get("股利年度", "")).strip()
                if code and year >= latest.get(code, ("",))[0]:
                    latest[code] = (year, row)
            for code, (_year, row) in latest.items():
                put(
                    code,
                    _sum_fields(row, [
                        "股東配發內容-盈餘分配之現金股利(元/股)",
                        "股東配發內容-法定盈餘公積、資本公積發放之現金(元/股)",
                    ]),
                    _sum_fields(row, [
                        "股東配發內容-盈餘轉增資配股(元/股)",
                        "股東配發內容-法定盈餘公積、資本公積轉增資配股(元/股)",
                    ]),
                )
            ok = True
        except Exception:
            pass
    return info, ok and bool(info)


def _roc_date_to_yyyymmdd(s):
    """民國日期字串（115/12/28 或 1151228）轉西元 YYYYMMDD 整數，失敗回 0。"""
    digits = re.sub(r"\D", "", str(s or ""))
    if len(digits) == 7:
        return (int(digits[:3]) + 1911) * 10000 + int(digits[3:])
    if len(digits) == 8:  # 已是西元
        return int(digits)
    return 0


def _disposition_active(period, today_yyyymmdd):
    """處置期間字串含起訖，訖日 >= 今天才算處置中；解析失敗保守視為處置中。"""
    parts = re.split(r"[～~]", str(period or ""))
    end = _roc_date_to_yyyymmdd(parts[-1]) if parts else 0
    return end == 0 or end >= today_yyyymmdd


def fetch_risk_exclusions():
    """
    重大利空排除清單：{code: 原因}，含處置中（上市 punish / 上櫃 disposal）、
    變更交易/全額交割（上市 TWT85U / 上櫃 tpex_cmode）、近一月營收年增 < -30%
    （上市/上櫃月營收彙總）。回傳 (excluded, ok_sources)：ok_sources 為成功
    抓到的來源數，0 表示全部失敗（呼叫端降級不擋篩選）。
    """
    today = int(datetime.now().strftime("%Y%m%d"))
    excluded = {}
    ok_sources = 0

    # 六個端點平行抓取，仍依原順序套用（setdefault 優先序不變：
    # 處置中 > 變更交易/全額交割 > 營收年減逾30%）
    fetched = _fetch_json_parallel([
        TWSE_PUNISH_URL, TPEX_DISPOSAL_URL, TWSE_ALTERED_URL,
        TPEX_CMODE_URL, TWSE_REVENUE_URL, TPEX_REVENUE_URL,
    ])
    (punish_rows, punish_ok), (disposal_rows, disposal_ok), \
        (altered_rows, altered_ok), (cmode_rows, cmode_ok) = fetched[:4]
    if punish_ok:
        for row in punish_rows:
            code = str(row.get("Code", "")).strip()
            if code and _disposition_active(row.get("DispositionPeriod"), today):
                excluded.setdefault(code, "處置中")
        ok_sources += 1
    if disposal_ok:
        for row in disposal_rows:
            code = str(row.get("SecuritiesCompanyCode", "")).strip()
            if code and _disposition_active(row.get("DispositionPeriod"), today):
                excluded.setdefault(code, "處置中")
        ok_sources += 1
    if altered_ok:
        for row in altered_rows:
            code = str(row.get("Code", "")).strip()
            if code:
                excluded.setdefault(code, "變更交易/全額交割")
        ok_sources += 1
    if cmode_ok:
        for row in cmode_rows:
            code = str(row.get("SecuritiesCompanyCode", "")).strip()
            if code and str(row.get("AlteredTrading", "")).strip() in ("Y", "Ｙ"):
                excluded.setdefault(code, "變更交易/全額交割")
        ok_sources += 1
    for revenue_rows, revenue_ok in fetched[4:]:
        if not revenue_ok:
            continue
        for row in revenue_rows:
            code = str(row.get("公司代號", "")).strip()
            yoy_raw = row.get("營業收入-去年同月增減(%)")
            if code and yoy_raw not in (None, "", "-"):
                if _to_float(yoy_raw) < REVENUE_DECLINE_LIMIT:
                    excluded.setdefault(code, "營收年減逾30%")
        ok_sources += 1
    return excluded, ok_sources


# --- 1. 核心雲端邏輯 ---
def has_gsheet_secrets():
    """是否已設定 Google Sheets service account secrets。"""
    if gspread is None or Credentials is None:
        return False
    try:
        return "gcp_service_account" in st.secrets
    except Exception:
        return False

def get_gsheet_client():
    scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
    creds = Credentials.from_service_account_info(st.secrets["gcp_service_account"], scopes=scope)
    return gspread.authorize(creds)

# 未設定 Google Sheets 時的預設追蹤清單（只存在 session，重新整理後還原）
DEFAULT_WATCHLIST = {
    "0050.TW": "元大台灣50",
    "1101.TW": "台泥",
    "1210.TW": "大成",
    "2002.TW": "中鋼",
    "2303.TW": "聯電",
    "2317.TW": "鴻海",
    "2330.TW": "台積電",
    "2454.TW": "聯發科",
    "2603.TW": "長榮",
    "2881.TW": "富邦金",
    "2891.TW": "中信金",
    "3711.TW": "日月光投控",
    "4938.TW": "和碩",
    "5880.TW": "合庫金",
    "^TWII": "台股大盤",
    "^VIX": "恐慌指數",
}


@st.cache_data(ttl=86400, show_spinner=False)
def _official_stock_maps():
    """上市櫃官方清單一次抓取，同時產出代號->名稱與代號->產業
    （24 小時快取）。v1.16.2 前名稱/產業各一份快取，冷啟動時同一份
    官方清單會抓兩次，是判讀卡冷開啟慢的原因之一。"""
    try:
        stocks, _status = fetch_tw_stock_list_with_status()
    except Exception:
        return {}, {}
    name_map = {s["ticker"]: s["name"] for s in stocks if s.get("name")}
    industry_map = {s["ticker"]: industry_name(s.get("industry", ""))
                    for s in stocks}
    return name_map, industry_map


def _official_stock_name_map():
    """上市櫃官方清單代號->名稱（名稱校正用）。"""
    return _official_stock_maps()[0]

def _is_valid_stock_name(name):
    name = str(name or "").strip()
    return bool(name) and name.lower() != "nan" and not name.isdigit()

def resolve_stock_name(ticker, current=""):
    """名稱空白/純數字（如追蹤清單存到「1」）時以官方清單校正。"""
    if _is_valid_stock_name(current):
        return str(current).strip()
    if ticker in DEFAULT_WATCHLIST:
        return DEFAULT_WATCHLIST[ticker]
    return _official_stock_name_map().get(ticker, str(current or "").strip())

def sanitize_watchlist_names(watchlist):
    return {t: resolve_stock_name(t, n) for t, n in (watchlist or {}).items()}

def get_user_credentials():
    # 優先：Google Sheets 的 users 分頁
    if has_gsheet_secrets():
        try:
            client = get_gsheet_client()
            sheet = client.open("MyWatchlist").worksheet("users")
            records = sheet.get_all_records()
            creds = {str(row['username']): str(row['password']) for row in records}
            if creds:
                return creds
        except Exception:
            pass
    # 次選：secrets 裡的 [app_users]（不用 Google Sheets 也能自訂帳號）
    try:
        if "app_users" in st.secrets:
            return {str(k): str(v) for k, v in st.secrets["app_users"].items()}
    except Exception:
        pass
    # 最後 fallback：示範帳號（公開部署前務必用上面任一方式改掉，見 README）
    return {"admin": "1234"}

def load_watchlist_from_google(username):
    """讀取清單，若無分頁則自動建立並預設台積電；未設定 secrets 時用本機預設清單"""
    default_dict = {"2330.TW": "台積電"}
    if not has_gsheet_secrets():
        return dict(DEFAULT_WATCHLIST)
    try:
        client = get_gsheet_client()
        spreadsheet = client.open("MyWatchlist")
        
        # 獲取所有分頁名稱，確保是最新的
        worksheet_list = [sh.title for sh in spreadsheet.worksheets()]
        
        if username not in worksheet_list:
            try:
                # 建立新分頁
                sheet = spreadsheet.add_worksheet(title=username, rows="100", cols="20")
                # 預設資料（app3 原有行為：新使用者雲端分頁預設只放台積電）
                header_and_default = [["ticker", "name"], ["2330.TW", "台積電"]]
                # 使用 update 寫入資料
                sheet.update("A1", header_and_default)
                st.toast(f"已為新使用者 {username} 建立雲端分頁！", icon="✅")
                return default_dict
            except Exception as e:
                st.error(f"建立分頁失敗: {e}")
                return default_dict
        else:
            # 分頁已存在，正常讀取
            sheet = spreadsheet.worksheet(username)
            records = sheet.get_all_values()
            if len(records) > 1:
                # 排除標題列並過濾空值
                return {row[0]: row[1] if len(row) > 1 else "" for row in records[1:] if row and row[0]}
            else:
                return default_dict
                
    except Exception as e:
        st.error(f"雲端連線異常: {e}")
        return default_dict
        
def save_watchlist_to_google(username, watchlist_dict):
    if not has_gsheet_secrets():
        # 本機 fallback：只更新 session（重新整理後還原為預設清單）
        st.session_state.watchlist_dict = dict(sorted(watchlist_dict.items()))
        st.toast("已更新追蹤清單（未設定 Google Sheets，僅本次連線有效）", icon="ℹ️")
        return
    try:
        client = get_gsheet_client()
        sheet = client.open("MyWatchlist").worksheet(username)
        sheet.clear()
        
        # --- 新增排序邏輯 ---
        # 將 dict 轉換為 list，並根據第一個元素 (ticker) 進行排序
        sorted_items = sorted(watchlist_dict.items(), key=lambda x: x[0])
        
        # 重新組合資料，加入標題列
        data = [["ticker", "name"]] + [[t, n] for t, n in sorted_items]
        
        sheet.update("A1", data)
        
        # 同步更新 session_state，確保 UI 上的下拉選單也會立即排序
        st.session_state.watchlist_dict = dict(sorted_items)
    except Exception as e:
        st.error(f"儲存並排序失敗: {e}")

# --- 2. 登入系統 ---
if "authenticated" not in st.session_state:
    st.set_page_config(page_title="登入 - 股市五線譜")
    st.title("🔐 樂活五線譜 Pro")
    if not has_gsheet_secrets():
        try:
            _has_app_users = "app_users" in st.secrets
        except Exception:
            _has_app_users = False
        if not _has_app_users:
            st.caption("尚未設定帳號 secrets，目前使用示範帳號 admin / 1234；公開部署前請依 README 設定自己的帳號。")
    with st.form("login"):
        user = st.text_input("帳號")
        pw = st.text_input("密碼", type="password")
        if st.form_submit_button("登入"):
            creds = get_user_credentials()
            if user in creds and creds[user] == pw:
                # --- 關鍵修正：登入成功後，立即清理所有快取 ---
                st.cache_data.clear() 
                
                st.session_state.authenticated = True
                st.session_state.username = user
                # 確保舊帳號的清單不會殘留
                if 'watchlist_dict' in st.session_state:
                    del st.session_state.watchlist_dict
                st.rerun()
            else: st.error("帳號或密碼錯誤")
    st.stop()

# --- 3. 初始化設定 ---
st.set_page_config(page_title="股市五線譜 Pro", layout="wide")
username = st.session_state.username
if 'watchlist_dict' not in st.session_state:
    st.session_state.watchlist_dict = sanitize_watchlist_names(
        load_watchlist_from_google(username))
elif any(not _is_valid_stock_name(n)
         for n in st.session_state.watchlist_dict.values()):
    st.session_state.watchlist_dict = sanitize_watchlist_names(
        st.session_state.watchlist_dict)

# 顏色配置與線段
lines_config = [
    ('TL+2SD', '#FF3131', '+2SD (天價)', 'dash'), 
    ('TL+1SD', '#FFBD03', '+1SD (偏高)', 'dash'), 
    ('TL', '#FFFFFF', '趨勢線 (合理)', 'solid'), 
    ('TL-1SD', '#0096FF', '-1SD (偏低)', 'dash'), 
    ('TL-2SD', '#00FF00', '-2SD (特價)', 'dash')
]

def calc_rsi(series, period):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def get_technical_indicators(df):
    # --- RSI 依時間週期切換 ---
    if time_frame == "日":
        rsi_periods = [7, 14]
    elif time_frame == "週":
        rsi_periods = [7, 14]
    elif time_frame == "月":
        rsi_periods = [7, 14]
    
    for p in rsi_periods:
        df[f'RSI{p}'] = calc_rsi(df['Close'], p)
    
    df.attrs['rsi_periods'] = rsi_periods
    # --------------------------

    # MACD (12, 26, 9)
    exp1 = df['Close'].ewm(span=12, adjust=False).mean()
    exp2 = df['Close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = exp1 - exp2
    df['Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
    
    # BIAS (20) & MA20 & 布林通道 & BandWidth
    df['MA20'] = df['Close'].rolling(window=20).mean()
    df['BIAS'] = ((df['Close'] - df['MA20']) / df['MA20']) * 100
    
    std20 = df['Close'].rolling(20).std()
    df['BB_up'] = df['MA20'] + 2 * std20
    df['BB_low'] = df['MA20'] - 2 * std20
    # 計算帶寬指標 (BandWidth) = (上軌 - 下軌) / 中心線
    df['BandWidth'] = (df['BB_up'] - df['BB_low']) / df['MA20']
    
    # MA 季線 (60)
    df['MA60'] = df['Close'].rolling(window=60).mean()
    return df

def check_advanced_alerts(watchlist, years, intraday_quotes=None,
                          use_adjusted_price=False, use_k_now=True):
    """多指標雷達：intraday_quotes 為批次盤中即時價（ticker -> quote）；
    台股缺報價退回收盤，指數等非台股維持 Yahoo。回傳 (alerts, 套用檔數)。"""
    alerts = []
    applied = 0
    for ticker, name in watchlist.items():
        quote = (intraday_quotes or {}).get(ticker)
        is_tw = ticker.endswith((".TW", ".TWO"))
        data = get_stock_data(
            ticker, years, "日", use_adjusted_price,
            use_k_now if not is_tw else False,
            intraday_quote=quote)
        if data:
            df, _ = data
            df = get_technical_indicators(df)
            
            # 取得最新一筆與前一筆數據 (判斷交叉)
            curr = df.iloc[-1]
            prev = df.iloc[-2]
            
            # --- 買進訊號條件 ---
            is_cheap = curr['Close'] <= curr['TL-1SD']
            tech_strong = (
                (prev['RSI14'] < 30 and curr['RSI14'] > 30) or       
                (prev['MACD'] < prev['Signal'] and curr['MACD'] > curr['Signal']) or 
                (prev['Close'] < curr['MA60'] and curr['Close'] > curr['MA60'])      
            )
            
            # --- 賣出訊號條件 ---
            is_expensive = curr['Close'] >= curr['TL+1SD']
            tech_weak = (
                (prev['RSI14'] > 70 and curr['RSI14'] < 70) or       
                (prev['MACD'] > prev['Signal'] and curr['MACD'] < curr['Signal'])    
            )

            if quote:
                applied += 1
            if is_cheap and tech_strong:
                alerts.append({"name": name, "type": "BUY", "reason": "位階偏低 + 技術面轉強"})
            elif is_expensive and tech_weak:
                alerts.append({"name": name, "type": "SELL", "reason": "位階偏高 + 技術面轉弱"})

    return alerts, applied

def calc_resonance_score(df):
    score = 0
    curr = df.iloc[-1]

    if curr['Close'] < curr['TL-2SD']:
        score += 40
    elif curr['Close'] < curr['TL-1SD']:
        score += 30
    elif curr['Close'] < curr['TL']:
        score += 20
    elif curr['Close'] < curr['TL+1SD']:
        score += 10

    ma_periods = df.attrs.get('ma_periods', [])
    if ma_periods:
        ma_mid = df[f'MA{ma_periods[len(ma_periods)//2]}'].iloc[-1]
        if curr['Close'] > ma_mid:
            score += 30
        elif abs(curr['Close'] - ma_mid) / ma_mid < 0.01:
            score += 15

    macd = curr['MACD']
    signal = curr['Signal']
    if macd > signal and macd > 0:
        score += 30
    elif macd > signal:
        score += 20
    elif macd > 0:
        score += 10

    return min(score, 100)

def calc_resonance_score_V2(df):
    score = 0
    curr = df.iloc[-1]

    if curr['Close'] < curr['TL-2SD']:
        score += 40
    elif curr['Close'] < curr['TL-1SD']:
        score += 30
    elif curr['Close'] < curr['TL']:
        score += 20
    elif curr['Close'] < curr['TL+1SD']:
        score += 10

    ma_periods = df.attrs.get('ma_periods', [])
    if len(ma_periods) >= 3:
        ma_short = df[f'MA{ma_periods[0]}'].iloc[-1]
        ma_mid   = df[f'MA{ma_periods[len(ma_periods)//2]}'].iloc[-1]
        ma_long  = df[f'MA{ma_periods[-1]}'].iloc[-1]
    
        if ma_short > ma_mid > ma_long:
            score += 20
        elif ma_short > ma_mid:
            score += 10

        if curr['Close'] > ma_mid:
            score += 10
        elif abs(curr['Close'] - ma_mid) / ma_mid < 0.01:
            score += 5

    macd = curr['MACD']
    signal = curr['Signal']
    macd_diff = macd - signal
    
    if macd_diff > 0 and macd > 0:
        score += min(30, 20 + macd_diff * 50)
    elif macd_diff > 0:
        score += min(20, 10 + macd_diff * 30)
    elif macd > 0:
        score += 5

    if curr['Close'] > curr['TL+1SD'] and macd_diff < 0:
        score -= 15
    
    if curr['Close'] < ma_long:
        score -= 10

    return max(0, min(score, 100))

def detect_market_pattern(df, slope):
    curr = df.iloc[-1]
    prev = df.iloc[-2]

    patterns = []
    W = 20
    window = df.iloc[-W:]

    x = np.arange(W)
    price_slope = np.polyfit(x, window['Close'], 1)[0]
    price_curve = np.polyfit(x, window['Close'], 2)[0]
    higher_lows = window['Low'].iloc[-5:].min() > window['Low'].iloc[:5].min()
    
    rsi_slope = np.polyfit(x, window['RSI14'], 1)[0]
    macd_slope = np.polyfit(x, window['MACD'], 1)[0]
    
    range_shrink = (
        window['High'].max() - window['Low'].min()
    ) < (
        df.iloc[-2*W:-W]['High'].max() -
        df.iloc[-2*W:-W]['Low'].min()
    )

    close = df['Close']
    high = df['High']
    low = df['Low']
    tl = df['TL']
    ma_periods = df.attrs.get('ma_periods', [])

    if (
        close.iloc[-20:].min() < df['TL-1SD'].iloc[-1] and
        close.iloc[-5:].mean() > close.iloc[-15:-5].mean() and
        df['RSI14'].iloc[-5:].mean() > df['RSI14'].iloc[-15:-5].mean() and
        -0.02 < price_slope < 0.05
    ):
        patterns.append("🟢 結構性底部（區間）")

    lookback = 50
    sub_df = df.iloc[-lookback:]
    first_min_idx = sub_df['Close'].idxmin()
    first_bottom_price = df.loc[first_min_idx, 'Close']

    right_df = df.loc[first_min_idx:].iloc[10:]
    if len(right_df) > 10:
        second_min_idx = right_df['Close'].idxmin()
        second_bottom_price = df.loc[second_min_idx, 'Close']
    
        if second_bottom_price > first_bottom_price * 0.98:
            post_prices = df.loc[second_min_idx:].iloc[:5]['Close'].values
            if len(post_prices) > 5:
                x = np.arange(5)
                slope_post, _, _, _, _ = stats.linregress(x, post_prices)
                if (
                    slope_post > 0 and
                    curr['Close'] > second_bottom_price and
                    curr['Close'] < curr['TL']
                ):
                    patterns.append("🟢 雙底確認（區間）")

    pole_window = 20
    flag_window = 8
    pole_return = close.iloc[-pole_window-flag_window:-flag_window].pct_change().sum()
    flag_range = high.iloc[-flag_window:].max() - low.iloc[-flag_window:].min()
    pole_range = high.iloc[-pole_window-flag_window:-flag_window].max() - \
                 low.iloc[-pole_window-flag_window:-flag_window].min()

    if (
        pole_return > 0.12 and
        flag_range < 0.5 * pole_range and
        close.iloc[-flag_window:].mean() > tl.iloc[-1] and
        slope > 0
    ):
        patterns.append("🟡 多頭旗形（區間）")

    if ma_periods:
        ma_s = df[f"MA{ma_periods[0]}"].iloc[-10:].mean()
        ma_l = df[f"MA{ma_periods[2]}"].iloc[-10:].mean()
        if abs(ma_s - ma_l) / ma_l < 0.01:
            patterns.append("🟡 均線糾結（區間）")

    lookback = 50
    sub_df = df.iloc[-lookback:]
    min_idx = sub_df['Close'].idxmin()
    bottom_price = df.loc[min_idx, 'Close']
    
    left_prices = df.loc[:min_idx].iloc[-5:]['Close'].values
    right_prices = df.loc[min_idx:].iloc[:5]['Close'].values

    if len(left_prices) == 5 and len(right_prices) == 5:
        x = np.arange(5)
        slope_left, _, _, _, _ = stats.linregress(x, left_prices)
        slope_right, _, _, _, _ = stats.linregress(x, right_prices)

        recent_prices = df['Close'].iloc[-10:]
        range_ratio = (recent_prices.max() - recent_prices.min()) / recent_prices.mean()

        if (
            slope_left < 0 and                 
            slope_right > 0 and                
            range_ratio <= 0.05 and             
            rsi_slope > 0 and                   
            curr['Close'] < curr['TL'] and      
            curr['Close'] > bottom_price * 1.05         
        ):
            patterns.append("🟢 碗型底（區間）")

    if (
        abs(price_slope) < 0.01 and
        range_shrink and
        45 < curr['RSI14'] < 55
    ):
        patterns.append("⚪ 區間盤整（區間）")

    if (
        df['High'].iloc[-50:].max() - df['Low'].iloc[-50:].min()
        < 1.5 * (curr['TL+1SD'] - curr['TL'])
    ):
        patterns.append("⚪ 箱型整理（區間）")

    if (
        price_slope <= 0 and
        price_curve < 0 and
        macd_slope < 0 and
        curr['Close'] > curr['TL+1SD']
    ):
        patterns.append("🔴 頭部形成（區間）")

    tri_window = 15
    hs = high.iloc[-tri_window:]
    ls = low.iloc[-tri_window:]

    h_slope = np.polyfit(range(tri_window), hs, 1)[0]
    l_slope = np.polyfit(range(tri_window), ls, 1)[0]

    if h_slope < 0 and l_slope > 0:
        patterns.append("⚪ 三角收斂（區間）")

    if ma_periods:
        ma_mid = df[f"MA{ma_periods[len(ma_periods)//2]}"]
        if (
            close.iloc[-5:].mean() < ma_mid.iloc[-5:].mean() and
            slope < 0
        ):
            patterns.append("🔴 跌破關鍵均線（區間）")

    if (
        curr['Close'] > prev['Close'] and
        curr['RSI14'] < prev['RSI14'] and
        curr['MACD'] < prev['MACD']
    ):
        patterns.append("🔴 趨勢末端（動能衰竭）")

    lookback = 10
    sub_df = df.iloc[-lookback:]
    min_idx = sub_df['Close'].idxmin()
    bottom_price = df.loc[min_idx, 'Close']
    
    left_prices = df.loc[:min_idx].iloc[-3:]['Close'].values
    right_prices = df.loc[min_idx:].iloc[:3]['Close'].values

    if len(left_prices) == 3 and len(right_prices) == 3:
        x = np.arange(3)
        slope_left, _, _, _, _ = stats.linregress(x, left_prices)
        slope_right, _, _, _, _ = stats.linregress(x, right_prices)

        if (
            slope_left < 0 and                 
            slope_right > 0 and                
            rsi_slope > 0 and                   
            curr['Close'] > bottom_price * 1.1         
        ):
            patterns.append("🟢 V 型反轉")

    if (
        abs(curr['Close'] - df['Close'].iloc[-6]) / df['Close'].iloc[-6] < 0.02 and
        curr['RSI14'] > df['RSI14'].iloc[-6] 
    ):
        patterns.append("🟢 雙底確認")

    if (
        df['Close'].iloc[-6] > curr['TL+1SD'] and
        curr['Close'] > curr['TL'] and
        curr['RSI14'] > 50
    ):
        patterns.append("🟡 多頭旗形（續行）")

    if (
        prev['Close'] > curr['TL+1SD'] and
        curr['Close'] < curr['TL'] and
        curr['MACD'] < prev['MACD']
    ):
        patterns.append("🔴 假突破")

    if (
        curr['RANGE_N'] <
        df['RANGE_N'].rolling(50).quantile(0.2).iloc[-1]
    ):
        patterns.append("⚪ 波動擠壓（即將爆發）")

    if (
        curr['RANGE_N'] < curr['RANGE_N_prev'] and
        abs(curr['Close'] - curr['TL']) / curr['TL'] < 0.01 and
        abs(curr['MACD']) < abs(prev['MACD'])
    ):
        patterns.append("⚪ 財訊盤整收斂")

    if (
        curr['RANGE_N'] < df['RANGE_N'].iloc[-2] and
        df['RANGE_N'].iloc[-2] < df['RANGE_N'].iloc[-3] and
        45 < curr['RSI14'] < 55
    ):
        patterns.append("🟡 三角收斂（突破前）")

    if (
        curr['Close'] > df['Close'].iloc[-11:-1].max() and
        df['RANGE_N'].iloc[-2] < df['RANGE_N'].iloc[-3] and
        curr['MACD'] > curr['Signal'] and
        curr['RSI14'] > 55
    ):
        patterns.append("🟡 盤整後上突破（起漲型）")

    if (
        curr['Close'] < curr['TL-1SD'] and
        curr['RSI7'] > prev['RSI7'] and
        curr['MACD'] > prev['MACD']
    ):
        patterns.append("🟢 結構性底部")

    if ma_periods:
        ma_mid = df[f"MA{ma_periods[len(ma_periods)//2]}"]
        if prev['Close'] < ma_mid.iloc[-2] and curr['Close'] > ma_mid.iloc[-1]:
            if curr['MACD'] > curr['Signal']:
                patterns.append("🟡 趨勢轉折")

    if (
        curr['Close'] > curr['TL+1SD'] and
        slope > 0 and
        curr['RSI14'] > 60 and
        curr['MACD'] > curr['Signal']
    ):
        patterns.append("🟡 強勢趨勢延伸（高檔鈍化）")

    if (
        curr['Close'] > curr['TL+2SD'] and
        curr['MACD'] < prev['MACD']
    ):
        patterns.append("🔴 過熱風險")
        
    if curr['Close'] < curr['TL-1SD'] and slope < 0 and curr['Close'] > curr['TL-2SD']:
        patterns.append("🔴 弱勢趨勢延續")

    if curr['RSI14'] < 20 and curr['Close'] < curr['TL-2SD']:
        patterns.append("🟢 超跌反彈觀察")

    if (
        curr['Close'] < prev['Close'] and
        curr['RSI14'] > prev['RSI14'] and
        curr['MACD'] > prev['MACD'] and
        curr['Close'] < curr['TL-1SD']
    ):
        patterns.append("🟢 底部背離（潛在反轉）")

    if ma_periods:
        ma_short = df[f"MA{ma_periods[0]}"]
        ma_long = df[f"MA{ma_periods[2]}"]
        if (
            abs(ma_short.iloc[-1] - ma_long.iloc[-1]) / ma_long.iloc[-1] < 0.01 and
            curr['Close'] > ma_short.iloc[-1] and
            curr['MACD'] > curr['Signal']
        ):
            patterns.append("🟡 均線糾結突破")

    if (
        curr['Close'] > curr['TL+1SD'] and
        curr['RSI14'] < prev['RSI14'] and
        curr['MACD'] < prev['MACD']
    ):
        patterns.append("🔴 多頭趨勢疲勞")

    if ma_periods:
        ma_mid = df[f"MA{ma_periods[len(ma_periods)//2]}"]
        if (
            prev['Close'] > ma_mid.iloc[-2] and
            curr['Close'] < ma_mid.iloc[-1] and
            slope < 0
        ):
            patterns.append("🔴 跌破關鍵均線")

    if (
        abs(curr['Close'] - curr['TL']) / curr['TL'] < 0.01 and
        abs(curr['RSI14'] - 50) < 5 and
        abs(curr['MACD']) < abs(prev['MACD'])
    ):
        patterns.append("⚪ 盤整收斂")

    # 量能訊號以估算全日量判斷；df['Volume'] 顯示用實際累積量
    vol_today = (df['VolumeEst'].iloc[-1] if 'VolumeEst' in df.columns
                 else df['Volume'].iloc[-1])
    vol_prev = df['Volume'].iloc[-2]
    if vol_today > vol_prev * 3:
        patterns.append("🔵 爆大量")
    
    return patterns

def build_resonance_rank(stock_list, time_frame):
    results = []
    for stock_id in stock_list:
        res = get_stock_data(stock_id, 3.5, time_frame)
        if not res:
            continue
        df = res[0]
        if df is None or len(df) < 50:
            continue

        score = calc_resonance_score(df)
        price = df.iloc[-1]['Close']

        results.append({
            "股票": stock_id,
            "價格": round(price, 2),
            "共振分數": score
        })

    return pd.DataFrame(results).sort_values("共振分數", ascending=False)

def score_label(score):
    if score >= 80: return "🟢 強烈偏多"
    if score >= 60: return "🟡 偏多"
    if score >= 40: return "⚪ 中性"
    if score >= 20: return "🟠 偏弱"
    return "🔴 高風險"

def summarize_patterns(patterns):
    if not patterns:
        return ["⚪ 無明顯型態"]

    priority = [
        "🟢 結構性底部",
        "🟢 底部背離（潛在反轉）",
        "🟡 趨勢轉折",
        "🟡 回檔不破趨勢",
        "🟡 均線糾結突破",
        "🟡 強勢趨勢延伸（高檔鈍化）",
        "⚪ 盤整收斂",
        "🔴 多頭趨勢疲勞",
        "🔴 過熱風險",
        "🔴 跌破關鍵均線",
        "🔴 弱勢趨勢延續",
        "🟢 超跌反彈觀察"
    ]

    result = []
    for p in priority:
        for pat in patterns:
            if p in pat and p not in result:
                result.append(p)

    for pat in patterns:
        if pat not in result:
            result.append(pat)

    return result

def update_pattern_history(ticker, patterns):
    if "pattern_history" not in st.session_state:
        st.session_state.pattern_history = {}

    hist = patterns
    st.session_state.pattern_history[ticker] = hist
    return " | ".join(hist) if hist else ""

def get_intraday_price(ticker):
    """今日即時 bar + 取價時間/來源。台股盤中優先鉅亨 cnyes 即時價
    （與掃描同一來源），失敗或非台股退回 Yahoo 1 分鐘線（約 20 分鐘延遲）。"""
    if ticker.endswith((".TW", ".TWO")) and is_market_open():
        code = ticker.split(".")[0]
        stock = {"code": code, "name": "", "ticker": ticker,
                 "market": "上櫃" if ticker.endswith(".TWO") else "上市",
                 "industry": ""}
        try:
            quotes, _meta = fetch_intraday_quotes([stock])
            q = quotes.get(code)
            if q and q["date"] == taipei_now().strftime("%Y-%m-%d"):
                return {
                    "open": q["open"], "high": q["high"], "low": q["low"],
                    "close": q["price"],
                    "volume": q["volume_lots"] * 1000,
                    "volume_est": estimate_full_day_volume_lots(
                        q.get("volume_lots", 0.0), q.get("time", "")) * 1000,
                    "date": q["date"], "time": q["time"],
                    "source": "鉅亨 cnyes" if q.get("source") == "cnyes"
                              else "證交所 MIS",
                }
        except Exception:
            pass
    try:
        df_i = yf.Ticker(ticker).history(
            period="1d",
            interval="1m"
        )
        if df_i.empty:
            return None

        last = df_i.iloc[-1]
        last_ts = pd.Timestamp(df_i.index[-1])

        return {
            "open": float(df_i.iloc[0]["Open"]),
            "high": float(df_i["High"].max()),
            "low": float(df_i["Low"].min()),
            "close": float(last["Close"]),
            "volume": float(df_i["Volume"].sum()),
            "volume_est": float(df_i["Volume"].sum()),
            "date": last_ts.strftime("%Y-%m-%d"),
            "time": last_ts.strftime("%H:%M:%S"),
            "source": "Yahoo Finance",
        }
    except Exception:
        return None
        
@st.cache_data(ttl=3600)
def get_full_stock_data(ticker_str):
    try:
        time.sleep(random.uniform(0.5, 1.5))
        stock = yf.Ticker(ticker_str)
        
        raw_info = dict(stock.info)
        shares = raw_info.get("sharesOutstanding")
        if not shares:
            try:
                shares = stock.fast_info.shares_outstanding
            except:
                shares = None

        df_inc = stock.financials
        df_q_inc = stock.quarterly_financials

        return {
            "info": raw_info,
            "shares": shares,
            "df_inc": df_inc if df_inc is not None else pd.DataFrame(),
            "df_q_inc": df_q_inc if df_q_inc is not None else pd.DataFrame(),
            "pe": raw_info.get("trailingPE"),
            "peg": raw_info.get("pegRatio"),
            "ps": raw_info.get("priceToSalesTrailing12Months"),
            "ins_held": raw_info.get("heldPercentInstitutions"),
            "short_ratio": raw_info.get("shortPercentOfFloat"),
            "net_margin": raw_info.get("netProfitMargins"),
        }
    except Exception as e:
        return None

def calc_fundamental_score_safe(info):
    if not info: return 0
    score = 0
    metrics = {
        "roe": info.get("returnOnEquity", 0) * 100 if info.get("returnOnEquity") else 0,
        "roa": info.get("returnOnAssets", 0) * 100 if info.get("returnOnAssets") else 0,
        "gm": info.get("grossMargins", 0) * 100 if info.get("grossMargins") else 0,
        "om": info.get("operatingMargins", 0) * 100 if info.get("operatingMargins") else 0,
        "debt": info.get("debtToEquity", 100) if info.get("debtToEquity") else 100,
        "rev_g": info.get("revenueGrowth", 0) * 100 if info.get("revenueGrowth") else 0,
        "eps_g": info.get("earningsQuarterlyGrowth", 0) * 100 if info.get("earningsQuarterlyGrowth") else 0,
    }
    
    score += 20 if metrics["roe"] > 20 else (10 if metrics["roe"] > 10 else 0)
    score += 10 if metrics["roa"] > 10 else (5 if metrics["roa"] > 5 else 0)
    score += 10 if metrics["gm"] > 50 else (5 if metrics["gm"] > 30 else 0)
    score += 10 if metrics["om"] > 30 else (5 if metrics["om"] > 15 else 0)
    score += 10 if metrics["debt"] < 50 else (5 if metrics["debt"] < 100 else 0)
    score += 10 if metrics["rev_g"] > 15 else (5 if metrics["rev_g"] > 5 else 0)
    score += 10 if metrics["eps_g"] > 15 else (5 if metrics["eps_g"] > 5 else 0)
    
    fcf = info.get("freeCashflow")
    m_cap = info.get("marketCap")
    if fcf and m_cap:
        f_yield = (fcf / m_cap) * 100
        score += 10 if f_yield > 5 else (5 if f_yield > 2 else 0)
        
    return score

def calc_eps_cagr_safe(df_inc, shares, years=3):
    try:
        if df_inc is None or df_inc.empty or not shares: return None
        net_inc = df_inc.loc["Net Income"]
        eps = (net_inc / shares)[::-1]
        if len(eps) < years + 1: return None
        start, end = eps.iloc[-(years+1)], eps.iloc[-1]
        if start <= 0: return None
        return ((end / start) ** (1 / years) - 1) * 100
    except: return None

def get_latest_eps_safe(df_inc, df_q_inc, shares):
    try:
        if not shares: return None, None, None, None, None
        ann_eps = (df_inc.loc["Net Income"].iloc[0] / shares) if not df_inc.empty else None
        ann_year = df_inc.columns[0].year if not df_inc.empty else None
        q_eps = (df_q_inc.loc["Net Income"].iloc[0] / shares) if not df_q_inc.empty else None
        q_date = df_q_inc.columns[0] if not df_q_inc.empty else None
        q_year, q_num = (q_date.year, (q_date.month - 1) // 3 + 1) if q_date else (None, None)
        return ann_eps, ann_year, q_eps, q_year, q_num
    except: return None, None, None, None, None

# --- 4. 側邊欄 ---
with st.sidebar:
    st.header("📋 追蹤清單")
    
    sorted_tickers = sorted(st.session_state.watchlist_dict.keys())
    display_options = [
        f"{t} - {st.session_state.watchlist_dict[t]}" for t in sorted_tickers
    ]
    
    selected_full_text = st.selectbox(
        "我的收藏", 
        options=["-- 手動輸入 --"] + display_options
    )
    
    st.divider()
    st.header("⚙️ 搜尋設定")
    
    if selected_full_text != "-- 手動輸入 --":
        quick_pick_ticker = selected_full_text.split(" - ")[0]
    else:
        quick_pick_ticker = ""

    # 用 session_state 管理代號，讓「篩選結果載入分析」也能寫入
    if "ticker_input_widget" not in st.session_state:
        st.session_state.ticker_input_widget = quick_pick_ticker or "2330.TW"
    if quick_pick_ticker and st.session_state.get("_prev_quick_pick") != quick_pick_ticker:
        st.session_state.ticker_input_widget = quick_pick_ticker
    st.session_state._prev_quick_pick = quick_pick_ticker

    ticker_input = st.text_input(
        "股票代號",
        key="ticker_input_widget",
        help="台股可只打代號（自動補 .TW；上櫃請打 .TWO，如 6488.TWO），美股直接打代號，指數如 ^TWII"
    ).upper().strip()
    if ticker_input.isdigit():
        ticker_input = f"{ticker_input}.TW"

    stock_name = resolve_stock_name(
        ticker_input, st.session_state.watchlist_dict.get(ticker_input, ""))
   
    st.divider()
    st.header("📊 顯示設定")
    time_frame = st.selectbox(
        "時間週期 (K線頻率)",
        options=["日", "週", "月"],
        index=0
    )
    years_input = st.slider("回測年數", 1.0, 10.0, 3.5, 0.5)
   
    # 注意：不要在每次 rerun 都 st.cache_data.clear()，否則快取永遠失效、
    # 全市場篩選結果也會被清掉。開關狀態改為傳入 get_stock_data 當快取鍵。
    use_k_now = st.sidebar.toggle(
        "啟用及時股價",
        value=True
    )

    use_adjusted_price = st.sidebar.toggle(
        "使用還原股價",
        value=False,
        help="開啟：適合長期趨勢；關閉：適合短線、實際成交價"
    )
    auto_adjust = use_adjusted_price
    actions = use_adjusted_price
    repair = use_adjusted_price

    show_all_signals = st.sidebar.toggle(
        "顯示全部訊號",
        value=True
    )

    show_weak_signal = st.sidebar.toggle(
        "顯示【弱】訊號",
        value=False,
        disabled=not show_all_signals
    )
    if not show_all_signals:
        buy_levels_to_show  = []
        sell_levels_to_show = []
    else:
        if show_weak_signal:
            buy_levels_to_show  = ['弱', '中', '強']
            sell_levels_to_show = ['弱', '中', '強']
        else:
            buy_levels_to_show  = ['中', '強']
            sell_levels_to_show = ['中', '強']

    if st.button("🔄 重新取價"):
        st.cache_data.clear()

    st.divider()
    if st.button("🚪 登出帳號"):
        st.cache_data.clear()
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

# --- 5. 核心運算 ---
# 歷史日 K 快取 5 分鐘；指標計算不快取，盤中掃描每次以最新即時價重算，
# 不會被舊快取凍結（原整包快取 5 分鐘）。
@st.cache_data(ttl=300)
def _download_daily_history(ticker, years, use_adjusted_price=False):
    end = datetime.now()
    start = end - timedelta(days=int(years * 365))
    df = yf.download(
        ticker,
        start=start,
        end=end,
        interval="1d",
        progress=False,
        auto_adjust=use_adjusted_price,
        actions=use_adjusted_price,
        repair=use_adjusted_price
    )
    if df is None or df.empty:
        return None
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df


def get_stock_data(ticker, years, time_frame="日", use_adjusted_price=False,
                   use_k_now=True, intraday_quote=None):
    """intraday_quote：批次盤中即時價 quote dict（fetch_intraday_quotes
    格式）；提供時以該價疊加今日 bar、量以累計量估算全日量，不再逐檔抓價。"""
    try:
        df = _download_daily_history(ticker, years, use_adjusted_price)
        if df is None or df.empty:
            return None
        df = df.copy()
        # Yahoo 盤中偶爾回傳今日未完成 bar（Close=NaN，如 ^TWII/0050），
        # 不剔除會讓最新價格/偏離 TL 顯示 nan；剔除後退回最後一根有效收盤。
        df = df[df['Close'].notna()]
        if df.empty:
            return None

        # 取價時間/來源（主畫面價格區顯示）：預設為歷史最後一根收盤
        quote_info = {
            "datetime": pd.Timestamp(df.index[-1]).strftime("%Y-%m-%d"),
            "kind": "收盤",
            "source": "Yahoo Finance",
        }
        # 還原股價與即時價（未還原）不一致，不疊加即時 bar
        if intraday_quote and not use_adjusted_price:
            q = intraday_quote
            intraday = {
                "open": q["open"], "high": q["high"], "low": q["low"],
                "close": q["price"],
                "volume": q.get("volume_lots", 0.0) * 1000,
                "volume_est": estimate_full_day_volume_lots(
                    q.get("volume_lots", 0.0), q.get("time", "")) * 1000,
                "date": q["date"], "time": q["time"],
                "source": "鉅亨 cnyes" if q.get("source") == "cnyes"
                          else "證交所 MIS",
            }
        else:
            intraday = (get_intraday_price(ticker)
                        if use_k_now and not use_adjusted_price else None)

        if intraday is not None:
            taipei_today = taipei_now()
            today_date = pd.Timestamp(
                intraday.get("date") or taipei_today.date())
            is_weekday = today_date.weekday() < 5
            has_volume = intraday["volume"] > 0
            # 台股只接受今日報價，避免昨日殘價疊到今日 bar
            is_today_quote = (
                not ticker.endswith((".TW", ".TWO"))
                or intraday.get("date")
                == taipei_today.strftime("%Y-%m-%d"))

            if is_weekday and has_volume and is_today_quote:
                # Volume=實際累積量（顯示用）；VolumeEst=估算全日量（量比/量能訊號用）
                df['VolumeEst'] = df['Volume']
                if today_date in df.index:
                    df.loc[today_date, ["Open", "High", "Low", "Close", "Volume"]] = [
                        intraday["open"],
                        intraday["high"],
                        intraday["low"],
                        intraday["close"],
                        intraday["volume"]
                    ]
                else:
                    new_row = pd.DataFrame(
                        {
                            "Open":   intraday["open"],
                            "High":   intraday["high"],
                            "Low":    intraday["low"],
                            "Close":  intraday["close"],
                            "Volume": intraday["volume"],
                            "VolumeEst": intraday.get(
                                "volume_est", intraday["volume"])
                        },
                        index=[today_date]
                    )
                    df = pd.concat([df, new_row])
                if today_date in df.index:
                    df.loc[today_date, "VolumeEst"] = intraday.get(
                        "volume_est", intraday["volume"])
                quote_info = {
                    "datetime": (f"{intraday['date']} {intraday['time']}"
                                 if intraday.get("date") else ""),
                    "kind": ("盤中即時" if is_market_open()
                             and ticker.endswith((".TW", ".TWO"))
                             else "收盤"),
                    "source": intraday.get("source", "Yahoo Finance"),
                }

        if time_frame == "週":
            df = df.resample(
                'W-FRI',
                label='right',     
                closed='right'     
            ).agg({
                'Open': 'first',   
                'High': 'max',     
                'Low': 'min',      
                'Close': 'last',   
                'Volume': 'sum',
                **({'VolumeEst': 'sum'} if 'VolumeEst' in df.columns else {})
            }).dropna()

        elif time_frame == "月":
            df = df.resample(
                'ME',
                label='right',     
                closed='right'     
            ).agg({
                'Open': 'first',   
                'High': 'max',     
                'Low': 'min',      
                'Close': 'last',   
                'Volume': 'sum',
                **({'VolumeEst': 'sum'} if 'VolumeEst' in df.columns else {})
            }).dropna()

        if time_frame == "日":
            ma_periods = [5, 10, 20, 60, 120]
        elif time_frame == "週":
            ma_periods = [4, 13, 26, 52, 104]
        elif time_frame == "月":
            ma_periods = [3, 6, 12, 24, 48, 96]

        for p in ma_periods:
            df[f'MA{p}'] = df['Close'].rolling(window=p).mean() 
            df[f'MA{p}_slope'] = df[f'MA{p}'].diff()

        df.attrs['ma_periods'] = ma_periods
        
        if time_frame == "日":
            fast_ma, slow_ma, trend_ma = 10, 20, 60
        elif time_frame == "週":
            fast_ma, slow_ma, trend_ma = 13, 26, 52
        elif time_frame == "月":
            fast_ma, slow_ma, trend_ma = 6, 12, 24

        rsi_periods = [7, 14]
        for p in rsi_periods:
            df[f'R-RSI{p}'] = calc_rsi(df['Close'], p)
        
        df.attrs['rsi_periods'] = rsi_periods
        
        Klow_9 = df['Low'].rolling(9).min()
        Khigh_9 = df['High'].rolling(9).max()
        Krsv = 100 * (df['Close'] - Klow_9) / (Khigh_9 - Klow_9)
        df['KK'] = Krsv.ewm(com=2).mean()
        df['KD'] = df['KK'].ewm(com=2).mean()
        
        exp1 = df['Close'].ewm(span=12, adjust=False).mean()
        exp2 = df['Close'].ewm(span=26, adjust=False).mean()
        df['M-MACD'] = exp1 - exp2
        df['M-Signal'] = df['M-MACD'].ewm(span=9, adjust=False).mean()
        
        df['buy_signal'] = (
            ((df['Close'] > df[f'MA{trend_ma}']) &
            (df['Close'] > df[f'MA{fast_ma}']) &
            (df['Close'].shift(1) <= df[f'MA{fast_ma}'].shift(1)) &
            (df['Close'] > df[f'MA{slow_ma}']) &
            (df[f'MA{fast_ma}_slope'] > 0) &
            (df[f'MA{fast_ma}_slope'].shift(1) > 0) &
            (df[f'MA{slow_ma}_slope'] > 0) &
            (df['Close'] > df['Open']) &
            (df['Close'].shift(1) < df['Open'].shift(1))) |
            ((df['M-MACD'] > df['M-Signal']) & (df['M-MACD'].shift(1) <= df['M-Signal'].shift(1))) |
            ((df['KK'] > df['KD']) & (df['KK'].shift(1) <= df['KD'].shift(1)) & (df['KK'].shift(1) < 20 ))
        )
        
        df['sell_signal'] = (
            ((df['Close'] < df[f'MA{trend_ma}']) &
            (df['Close'] < df[f'MA{fast_ma}']) &
            (df['Close'].shift(1) >= df[f'MA{fast_ma}'].shift(1)) &
            (df['Close'] < df[f'MA{slow_ma}']) &
            (df[f'MA{fast_ma}_slope'] < 0) &
            (df[f'MA{fast_ma}_slope'].shift(1) < 0) &
            (df[f'MA{slow_ma}_slope'] < 0) &
            (df['Close'] < df['Open']) &
            (df['Close'].shift(1) > df['Open'].shift(1))) |
            ((df['M-MACD'] < df['M-Signal']) & (df['M-MACD'].shift(1) >= df['M-Signal'].shift(1))) |
            ((df['KK'] < df['KD']) & (df['KK'].shift(1) >= df['KD'].shift(1)) & (df['KK'].shift(1) > 60 ))
        )

        df['buy_score'] = 0
        df.loc[
            (df['Close'] > df[f'MA{trend_ma}']) &
            (df[f'MA{fast_ma}'] > df[f'MA{slow_ma}']) &
            (df[f'MA{slow_ma}'] > df[f'MA{trend_ma}']),
            'buy_score'
        ] += 3
        df.loc[
            (df[f'MA{fast_ma}_slope'] > 0) &
            (df[f'MA{fast_ma}_slope'].shift(1) > 0),
            'buy_score'
        ] += 1
        df.loc[
            (df['M-MACD'] > df['M-Signal']) &
            (df['M-MACD'].shift(1) <= df['M-Signal'].shift(1)),
            'buy_score'
        ] += 1
        df.loc[
            (df['KK'] > df['KD']) & 
            (df['KK'].shift(1) <= df['KD'].shift(1)),
            'buy_score'
        ] += 1
        df.loc[
            (df['Close'] > df['Open']) &
            ((df['Close'] - df['Open']) > 0.5 * (df['High'] - df['Low'])),
            'buy_score'
        ] += 1

        df['sell_score'] = 0
        df.loc[
            (df['Close'] < df[f'MA{trend_ma}']) &
            (df[f'MA{fast_ma}'] < df[f'MA{slow_ma}']) &
            (df[f'MA{slow_ma}'] < df[f'MA{trend_ma}']),
            'sell_score'
        ] += 3
        df.loc[
            (df[f'MA{fast_ma}_slope'] < 0) &
            (df[f'MA{fast_ma}_slope'].shift(1) < 0),
            'sell_score'
        ] += 1
        df.loc[
            (df['M-MACD'] < df['M-Signal']) &
            (df['M-MACD'].shift(1) >= df['M-Signal'].shift(1)),
            'sell_score'
        ] += 1
        df.loc[
            (df['KK'] < df['KD']) & 
            (df['KK'].shift(1) >= df['KD'].shift(1)),
            'sell_score'
        ] += 1
        df.loc[
            (df['Close'] < df['Open']) &
            ((df['Open'] - df['Close']) > 0.5 * (df['High'] - df['Low'])),
            'sell_score'
        ] += 1

        df['buy_level'] = pd.cut(
            df['buy_score'],
            bins=[-1, 2, 4, 7],
            labels=['弱', '中', '強']
        )
        df['sell_level'] = pd.cut(
            df['sell_score'],
            bins=[-1, 2, 4, 7],
            labels=['弱', '中', '強']
        )

        df = df.reset_index()
        df = df.rename(columns={df.columns[0]: "Date"})
        df['x'] = np.arange(len(df))
        
        x = df['x'].values
        y = df['Close'].values

        if time_frame == "週":
            w = np.linspace(0.3, 1.0, len(x)) ** 2
            slope, intercept = np.polyfit(x, y, 1, w=w)
            y_hat = slope * x + intercept
            r_squared = 1 - np.sum(w * (y - y_hat)**2) / np.sum(w * (y - np.average(y, weights=w))**2)
        else:
            slope, intercept, r_value, _, _ = stats.linregress(x, y)
            r_squared = r_value ** 2

        df['TL'] = slope * x + intercept

        if time_frame == "日":
            sd1, sd2 = 1.0, 2.0
        elif time_frame == "週":
            sd1, sd2 = 1.2, 2.4
        elif time_frame == "月":
            sd1, sd2 = 1.5, 3.0

        std = np.std(df['Close'] - df['TL'])
        df['TL+1SD'] = df['TL'] + sd1 * std
        df['TL-1SD'] = df['TL'] - sd1 * std
        df['TL+2SD'] = df['TL'] + sd2 * std
        df['TL-2SD'] = df['TL'] - sd2 * std

        # 加入技術指標計算 (含 BIAS、MA20、BB_up、BB_low、BandWidth)
        df = get_technical_indicators(df)        
        
        low_9 = df['Low'].rolling(9).min()
        high_9 = df['High'].rolling(9).max()
        rsv = 100 * (df['Close'] - low_9) / (high_9 - low_9)
        df['K'] = rsv.ewm(com=2).mean()
        df['D'] = df['K'].ewm(com=2).mean()

        if time_frame == "日":
            h_window = 100      
            band_pct = 0.10
        elif time_frame == "週":
            h_window = 52       
            band_pct = 0.15
        elif time_frame == "月":
            h_window = 24       
            band_pct = 0.20
        
        df['H_TL'] = df['Close'].rolling(window=h_window, min_periods=h_window//2).mean()
        df['H_TL+1SD'] = df['H_TL'] * (1 + band_pct)
        df['H_TL-1SD'] = df['H_TL'] * (1 - band_pct)

        df['dP'] = df['Close'].diff()
        df['ddP'] = df['dP'].diff()
        
        N = 10
        df['RANGE_N'] = (
            df['High'].rolling(N).max() -
            df['Low'].rolling(N).min()
        )
        df['RANGE_N_prev'] = df['RANGE_N'].shift(1)
        
        df.attrs["quote_info"] = quote_info
        return df, (slope, r_squared)
    except Exception:
        return None

def fetch_watchlist_intraday(watchlist, use_adjusted_price=False):
    """追蹤清單三掃描共用：批次抓盤中即時價（鉅亨 cnyes 為主、MIS 補漏）。
    回傳 (quotes_by_ticker, info)；非盤中/休市/取得不足一半/還原股價模式
    回傳空 quotes 並在 info["message"] 說明退回收盤。指數不抓，維持 Yahoo。"""
    info = {"applied": 0, "trade_date": None, "quote_time": None,
            "source": "", "message": ""}
    eligible = [
        {"code": t.split(".")[0], "name": name, "ticker": t,
         "market": "上櫃" if t.endswith(".TWO") else "上市", "industry": ""}
        for t, name in (watchlist or {}).items()
        if t.endswith((".TW", ".TWO"))
    ]
    if use_adjusted_price:
        info["message"] = "還原股價模式與盤中即時價（未還原）不一致，本次以收盤價掃描。"
        return {}, info
    if not is_market_open():
        info["message"] = "目前非盤中交易時段（09:00–13:30），本次以收盤價掃描。"
        return {}, info
    if not eligible:
        info["message"] = "追蹤清單無台股標的，本次以收盤價掃描。"
        return {}, info
    try:
        fetched, meta = fetch_intraday_quotes(eligible)
    except Exception:
        fetched, meta = {}, {}
    today = taipei_now().strftime("%Y-%m-%d")
    if meta.get("trade_date") != today:
        info["message"] = "今日尚無盤中報價（可能為休市日），本次以收盤價掃描。"
        return {}, info
    if meta.get("ok", 0) < len(eligible) * 0.5:
        info["message"] = "盤中即時價取得檔數不足，本次退回收盤掃描。"
        return {}, info
    quotes = {s["ticker"]: fetched[s["code"]]
              for s in eligible if s["code"] in fetched}
    info.update({"applied": len(quotes), "trade_date": meta.get("trade_date"),
                 "quote_time": meta.get("quote_time"),
                 "source": meta.get("source", "")})
    return quotes, info


def render_watchlist_intraday_caption(info):
    if info.get("applied"):
        st.caption(
            f"⚡ 盤中即時價掃描｜報價時間 {info.get('trade_date')} "
            f"{info.get('quote_time') or ''}（{info.get('source')}，"
            f"套用 {info['applied']} 檔）；成交量為實際量；量比以累計量估算全日量，僅供參考；指數維持 Yahoo。"
        )
    elif info.get("message"):
        st.caption(info["message"])


@st.cache_data(ttl=3600)
def get_vix_index():
    try:
        vix = yf.Ticker("^VIX")
        hist = vix.history(period="5d")
        if not hist.empty:
            return round(float(hist['Close'].iloc[-1]), 2)
        else:
            return 0.0
    except Exception as e:
            print(f"Error: {e}")
            return 0.0

@st.cache_data(ttl=24 * 3600, show_spinner=False)
def _cached_dividend_info():
    return fetch_dividend_info()


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def _cached_risk_exclusions():
    return fetch_risk_exclusions()


# ---------- 個股判讀卡（v1.16.0）----------
# 篩選負責找股票，判讀卡把選中一檔的狀態/趨勢/位階/型態/殖利率/
# 注意點/下一步觸發與轉弱價一句話講完，方便決定要不要加入追蹤。
# 規則透明、不預測：狀態/趨勢/位階/觸發價沿用本次掃描 metrics
# （低基期/強勢/月K/掉出榜追蹤/產業清單共用同一函式，不重掃全市場）；
# 型態沿用主畫面「🧠 市場型態判讀」同一套 detect_market_pattern +
# summarize_patterns，只抓選中一檔日K（5 分鐘快取，失敗顯示 — 不擋卡）；
# 主畫面判讀卡在日K 3.5 年時重用主畫面已載入 df/型態不重抓（v1.16.2）；
# 殖利率/利空（處置/全額交割/營收年減逾30%）沿用官方 OpenAPI 快取，
# 冷快取時平行抓取，抓取失敗在注意點註明未檢查，不假裝沒事。


@st.cache_data(ttl=300, show_spinner=False)
def _cached_stock_pattern(ticker, data_date):
    """選中一檔的市場型態（與主畫面同一判讀）；data_date 進快取鍵，
    掃描資料更新後型態跟著重算。抓不到/判讀失敗回 None。"""
    try:
        data = get_stock_data(ticker, 3.5, "日")
        if not data:
            return None
        df, (slope, _r2) = data
        if df is None or len(df) < 60:
            return None
        patterns = summarize_patterns(detect_market_pattern(df, slope))
        return " | ".join(patterns) if patterns else "⚪ 無明顯型態"
    except Exception:
        return None


def _card_num(row, key):
    try:
        v = float(row.get(key))
    except (TypeError, ValueError):
        return None
    return None if v != v else v  # NaN -> None，卡上不顯示 nan


def _render_stock_card(row, pattern_text=None, pattern_provided=False,
                       dividend_info=None, risk_info=None):
    """row：metrics 一列（dict 或 Series，欄位缺漏自動降級顯示 —）。
    pattern_provided=True 時型態文字由呼叫端以已載入資料算好傳入，
    不再重抓歷史；dividend_info/risk_info 為呼叫端平行預抓的
    (資料, ok) tuple，未提供時在此平行抓取（冷快取時兩組官方
    OpenAPI 不再循序等待）。顯示定義與文字不變。"""
    row = dict(row)
    code = str(row.get("代號", ""))
    name = str(row.get("名稱", ""))
    industry = str(row.get("產業", "") or "")
    price = _card_num(row, "現價")
    ma20, ma60, ma240 = (_card_num(row, "MA20"), _card_num(row, "MA60"),
                         _card_num(row, "MA240"))
    rsi = _card_num(row, "RSI14")
    macd_hist = _card_num(row, "MACD柱")
    dist60 = _card_num(row, "距前60日高點%")
    if dist60 is None:
        dist60 = _card_num(row, "突破幅度%")
    prev_high60 = _card_num(row, "前60日高點")
    if prev_high60 is None and price and dist60 is not None \
            and dist60 > -100:
        prev_high60 = price / (1 + dist60 / 100)
    low60 = _card_num(row, "近60日低點")
    dev_tl = _card_num(row, "偏離TL%")
    level = str(row.get("五線譜位階", "—") or "—")
    signals = str(row.get("觸發訊號", "") or "")
    dist_top = _card_num(row, "距盤整上緣%")
    month_gain = _card_num(row, "當月漲幅%")

    # 狀態（依序判定，門檻與各篩選既有定義一致）
    if row.get("突破確認旗標") or (dist60 is not None and dist60 >= 0):
        state = "🚀 已突破前60日高點"
        if row.get("突破確認"):
            state += f"（{row['突破確認']}）"
    elif dist_top is not None and dist_top > 2:
        state = f"🚀 已突破月K盤整上緣（{dist_top:+.1f}%）"
    elif dist60 is not None and dist60 >= -5:
        state = f"👀 接近突破（距前60日高點 {dist60:+.1f}%）"
    elif dist_top is not None and dist_top >= -10:
        state = f"🌙 月K低檔盤整接近上緣（距上緣 {dist_top:+.1f}%）"
    elif dist_top is not None:
        state = f"🌙 月K低檔盤整（距上緣 {dist_top:+.1f}%）"
    elif (_card_num(row, "區間位置%") is not None
          and _card_num(row, "區間位置%") <= 40
          and (dev_tl is None or dev_tl < 0)):
        state = "低檔盤整"
    elif (price and ma20 and ma60 and ma240
          and ma20 > ma60 > ma240 and price > ma60):
        state = "多頭趨勢"
    elif price and ma60 and ma240 and price < ma60 and price < ma240:
        state = "弱勢整理（季線、年線之下）"
    else:
        state = "整理中"

    # 趨勢：季線/年線上下、均線排列、MACD、RSI（舊掃描快取缺欄位時
    # 退回觸發訊號文字，並在卡尾註明重新掃描）
    trend_parts = []
    if price and ma60:
        trend_parts.append(
            f"{'站上' if price > ma60 else '跌破'}季線（MA60 {ma60:.2f}）")
    if price and ma240:
        trend_parts.append(
            f"{'站上' if price > ma240 else '跌破'}年線（MA240 {ma240:.2f}）")
    if ma20 and ma60 and ma240 and ma20 > ma60 > ma240:
        trend_parts.append("均線多頭排列")
    elif "均線糾結後轉強" in signals:
        trend_parts.append("均線糾結後轉強")
    elif "均線轉強" in signals or row.get("均線轉強"):
        trend_parts.append("月均線轉強")
    if macd_hist is not None:
        trend_parts.append(
            f"MACD {'翻紅' if macd_hist > 0 else '翻綠'}（柱 {macd_hist:+.3f}）")
    if rsi is not None:
        trend_parts.append(f"RSI {rsi:.0f}")
    if not trend_parts:
        trend_parts.append(signals if signals and signals != "—" else "—")

    # 股利/利空官方資料：呼叫端未預抓時平行抓取（各自仍走原快取，
    # 冷快取時不再循序等兩組 OpenAPI）；殖利率欄位已有值時不抓股利
    yield_pct = _card_num(row, "殖利率%")
    if dividend_info is None and yield_pct is None and risk_info is None:
        with ThreadPoolExecutor(max_workers=2) as _pool:
            _div_future = _pool.submit(_cached_dividend_info)
            _risk_future = _pool.submit(_cached_risk_exclusions)
            try:
                dividend_info = _div_future.result()
            except Exception:
                dividend_info = ({}, False)
            try:
                risk_info = _risk_future.result()
            except Exception:
                risk_info = ({}, 0)

    # 殖利率：低基期結果列已有欄位直接用；其他區塊查官方快取
    yield_txt = None
    if yield_pct is not None:
        yield_txt = f"{yield_pct:.2f}%"
    else:
        if dividend_info is not None:
            _div_info, _div_ok = dividend_info
        else:
            try:
                _div_info, _div_ok = _cached_dividend_info()
            except Exception:
                _div_info, _div_ok = {}, False
        _d = _div_info.get(code, {}) if _div_ok else {}
        if _d.get("yield_pct") is not None:
            yield_txt = f"{float(_d['yield_pct']):.2f}%"
        elif _d.get("cash") and price:
            yield_txt = f"{float(_d['cash']) / price * 100:.2f}%"
        elif code in _div_info:
            yield_txt = "0.00%（無配息紀錄）"
        else:
            yield_txt = "—（無資料）" if _div_ok else "—（股利資料抓取失敗）"

    # 注意點
    notes = []
    if risk_info is not None:
        _risk, _risk_ok = risk_info
    else:
        try:
            _risk, _risk_ok = _cached_risk_exclusions()
        except Exception:
            _risk, _risk_ok = {}, 0
    if isinstance(_risk, dict) and _risk.get(code):
        notes.append(f"⚠️ {_risk[code]}")
    elif not _risk_ok:
        notes.append("利空清單抓取失敗，處置/全額交割/營收衰退未檢查")
    if row.get("掉出原因"):
        notes.append(f"掉出低基期榜：{row['掉出原因']}")
    if row.get("破底中"):
        notes.append("破底中（近60日低點貼著區間低點）")
    if rsi is not None and rsi > 70:
        notes.append(f"RSI {rsi:.0f} 偏熱")
    if rsi is not None and rsi < 30:
        notes.append(f"RSI {rsi:.0f} 超賣")
    vol_ratio = _card_num(row, "量比20/60")
    if vol_ratio is not None and vol_ratio < 0.8:
        notes.append(f"量比 20/60 僅 {vol_ratio:.2f}，量能偏弱")
    avg_vol = _card_num(row, "20日均量(張)")
    if avg_vol is not None and avg_vol < 500:
        notes.append(f"20日均量 {avg_vol:,.0f} 張，流動性偏低")
    month_vol = _card_num(row, "月量比")
    if month_vol is not None and month_vol < 1:
        notes.append(f"月量比 {month_vol:.2f}，當月量能未放大")
    if month_gain is not None and month_gain > 20:
        notes.append(f"當月已漲 {month_gain:+.1f}%，屬已起漲、追高風險")
    if level in ("🟠 偏高", "🔴 天價"):
        notes.append(f"五線譜位階{level[2:]}，不在低檔")
    if dist60 is not None and -5 <= dist60 < 0:
        notes.append(f"距突破還差 {abs(dist60):.1f}%（站上前60日高點才確認）")
    if not notes:
        notes.append("無明顯警示（規則檢查範圍內）")

    # 下一步觸發價 / 轉弱價
    trigger_txt = "—"
    if prev_high60:
        gap = (prev_high60 / price - 1) * 100 if price else None
        trigger_txt = f"前60日高點 {prev_high60:.2f}"
        if gap is not None:
            trigger_txt += (f"（距現價 {gap:+.1f}%）" if gap > 0
                            else "（現價已站上）")
    base_top = _card_num(row, "盤整上緣")
    if base_top:
        trigger_txt += f"；月K盤整上緣 {base_top:.2f}"
    if price and ma60 and price > ma60:
        weak_txt = f"跌破季線 MA60 {ma60:.2f} 轉弱"
    elif low60:
        weak_txt = f"跌破近60日低點 {low60:.2f} 轉弱"
        if ma60:
            weak_txt += f"；站回季線 MA60 {ma60:.2f} 才轉強"
    elif ma60:
        weak_txt = f"站回季線 MA60 {ma60:.2f} 才轉強"
    else:
        weak_txt = "—"

    pattern = pattern_text if pattern_provided else _cached_stock_pattern(
        str(row.get("ticker", "")), str(row.get("資料日期", "")))
    price_txt = f"{price:.2f}" if price else "—"
    st.markdown(
        f"#### 🪪 個股判讀卡：{code} {name}"
        + (f"（{industry}）" if industry else ""))
    st.markdown(f"**狀態**：{state}｜現價 {price_txt}")
    st.markdown(f"**趨勢**：{'、'.join(trend_parts)}")
    st.markdown(
        f"**位階**：{level}"
        + (f"（偏離TL {dev_tl:+.1f}%）" if dev_tl is not None else ""))
    st.markdown(f"**型態**：{pattern if pattern else '—（型態判讀資料抓取失敗）'}")
    st.markdown(f"**殖利率**：{yield_txt}")
    st.markdown(f"**注意點**：{'；'.join(notes)}")
    st.markdown(f"**下一步**：觸發價 {trigger_txt}｜轉弱價 {weak_txt}")
    if ma60 is None and rsi is None:
        st.caption("目前是舊版掃描快取，重新掃描後判讀欄位才完整。")



def _official_stock_industry_map():
    """上市櫃官方清單 ticker->產業（主畫面判讀卡用，與名稱共用同一份
    24 小時快取，不再重抓官方清單）。"""
    return _official_stock_maps()[1]


@st.cache_data(ttl=300, show_spinner=False)
def _cached_main_card_metrics(ticker, data_date, quote_datetime,
                              last_close, n_rows, use_adjusted_price,
                              use_k_now, _card_df, _intraday):
    """主畫面判讀卡 metrics 快取（5 分鐘，與歷史日K快取同壽命）：
    以代號+資料日期+取價時間+最新收盤為鍵，開關切換/重跑不重算；
    盤中取價時間或收盤變動即自動重算。_card_df 不進快取鍵，
    由呼叫端保證與鍵對應同一份資料。"""
    return analyze_ticker(_card_df, 3, intraday=_intraday)


def _pattern_text_from_df(df, slope, patterns=None):
    """以已載入日K算型態文字，與 _cached_stock_pattern 同定義
    （summarize_patterns(detect_market_pattern)），不重抓歷史。
    資料不足/判讀失敗回 None，卡上顯示 —。"""
    try:
        if df is None or len(df) < 60:
            return None
        if patterns is None:
            patterns = detect_market_pattern(df, slope)
        summarized = summarize_patterns(patterns)
        return " | ".join(summarized) if summarized else "⚪ 無明顯型態"
    except Exception:
        return None


def _render_main_stock_card(ticker, name, use_adjusted_price, use_k_now,
                            main_df=None, main_slope=None,
                            main_patterns=None):
    """主畫面圖表下方判讀卡：以日K（3.5 年）重算與篩選卡同定義的
    metrics（analyze_ticker，盤整年數 3 年），共用
    _render_stock_card 顯示。左側週期切週/月時判讀仍以日K為準，
    與篩選卡一致；還原股價/即時股價開關跟隨主畫面設定。
    盤中量比以估算全日量（VolumeEst）計算，與篩選掃描一致。

    v1.16.2 速度優化（定義/顯示不變）：主畫面已是日K 3.5 年時直接
    重用其 df/斜率/型態，不再重跑 get_stock_data（含未快取的即時價
    抓取與整套指標重算）；產業/股利/利空三組官方資料平行預抓，
    且與取價重疊；metrics 依代號+資料日期快取。"""
    # 官方資料平行預抓，與下方取價/運算重疊；失敗降級與原路徑相同
    _pool = ThreadPoolExecutor(max_workers=3)
    _industry_future = _pool.submit(_official_stock_industry_map)
    _dividend_future = _pool.submit(_cached_dividend_info)
    _risk_future = _pool.submit(_cached_risk_exclusions)
    try:
        if main_df is not None:
            df, slope = main_df, main_slope
        else:
            data = get_stock_data(ticker, 3.5, "日",
                                  use_adjusted_price, use_k_now)
            if not data:
                st.caption("個股判讀卡資料抓取失敗。")
                return
            df, (slope, _r2) = data
        if df is None or df.empty or "Date" not in df.columns:
            st.caption("個股判讀卡資料抓取失敗。")
            return
        card_df = df.set_index("Date").copy()
        if "VolumeEst" in card_df.columns:
            card_df["Volume"] = card_df["VolumeEst"].fillna(
                card_df["Volume"])
        quote_info = df.attrs.get("quote_info") or {}
        metrics = _cached_main_card_metrics(
            ticker,
            pd.Timestamp(df["Date"].iloc[-1]).strftime("%Y-%m-%d"),
            str(quote_info.get("datetime", "")),
            float(df["Close"].iloc[-1]),
            len(df),
            use_adjusted_price,
            use_k_now,
            card_df,
            quote_info.get("kind") == "盤中即時",
        )
        if not metrics:
            st.caption("歷史資料不足，無法產生個股判讀卡。")
            return
        # 型態原定義以未還原+即時價日K判讀（_cached_stock_pattern
        # 預設參數）；主畫面設定相同時直接用已載入 df/型態，
        # 設定不同時維持原快取路徑，不改變判讀定義
        if not use_adjusted_price and use_k_now:
            pattern_text = _pattern_text_from_df(df, slope, main_patterns)
            pattern_provided = True
        else:
            pattern_text, pattern_provided = None, False
        try:
            industry_map = _industry_future.result()
        except Exception:
            industry_map = {}
        try:
            dividend_info = _dividend_future.result()
        except Exception:
            dividend_info = ({}, False)
        try:
            risk_info = _risk_future.result()
        except Exception:
            risk_info = ({}, 0)
        code = (ticker.split(".")[0]
                if ticker.endswith((".TW", ".TWO")) else ticker)
        row = {
            "代號": code,
            "名稱": name,
            "產業": industry_map.get(ticker, ""),
            "ticker": ticker,
            **metrics,
        }
        _render_stock_card(row, pattern_text=pattern_text,
                           pattern_provided=pattern_provided,
                           dividend_info=dividend_info,
                           risk_info=risk_info)
    finally:
        _pool.shutdown(wait=False)


# --- 6. 介面形式恢復 ---
col_title, col_btn = st.columns([4, 1])
with col_title:
    st.markdown(f'#  {ticker_input} ({stock_name})', unsafe_allow_html=True, help="若無法顯示資料，請按🔄重新取價")

with col_btn:
    if ticker_input in st.session_state.watchlist_dict:
        if st.button("➖ 移除追蹤"):
            del st.session_state.watchlist_dict[ticker_input]
            save_watchlist_to_google(username, st.session_state.watchlist_dict)
            st.rerun()
    else:
        new_name = st.text_input("股票中文名稱")
        if st.button("➕ 加入追蹤"):
            st.session_state.watchlist_dict[ticker_input] = resolve_stock_name(ticker_input, new_name)
            save_watchlist_to_google(username, st.session_state.watchlist_dict)
            st.rerun()

result = get_stock_data(ticker_input, years_input, time_frame, use_adjusted_price, use_k_now)
vix_val = get_vix_index()

if result:
    df, (slope, r_squared) = result
    curr = float(df['Close'].iloc[-1]); tl_last = df['TL'].iloc[-1]
    dist_pct = ((curr - tl_last) / tl_last) * 100

    patterns = detect_market_pattern(df, slope)
    if patterns:
        st.markdown("### 🧠 市場型態判讀")
        for p in patterns:
            st.write(p)
    
    if curr > df['TL+2SD'].iloc[-1]: status_label = "🔴 天價"
    elif curr > df['TL+1SD'].iloc[-1]: status_label = "🟠 偏高"
    elif curr > df['TL-1SD'].iloc[-1]: status_label = "⚪ 合理"
    elif curr > df['TL-2SD'].iloc[-1]: status_label = "🔵 偏低"
    elif curr < df['TL-2SD'].iloc[-1]: status_label = "🟢 特價"
    else: status_label = "—"

    if vix_val >= 30: vix_status = "🔴 恐慌"
    elif vix_val > 15: vix_status = "🟠 警戒"
    elif round(vix_val) == 15: vix_status = "⚪ 穩定"
    elif vix_val > 0: vix_status = "🔵 樂觀"
    else: vix_status = "🟢 極致樂觀"

    if len(df) >= 2:
        today_close = df["Close"].iloc[-1]
        yesterday_close = df["Close"].iloc[-2]
        change_pct = (today_close - yesterday_close) / yesterday_close * 100
    else:
        change_pct = 0

    last_buy  = bool(df['buy_signal'].iloc[-1])
    last_sell = bool(df['sell_signal'].iloc[-1])
    icon = "—"
    lvl = ""
    if last_buy:
        lvl = str(df['buy_level'].iloc[-1])
        icon = f"▲ {lvl}"
    elif last_sell:
        lvl = str(df['sell_level'].iloc[-1])
        icon = f"▼ {lvl}"
    
    bw_5d_min = df['BandWidth'].tail(5).min() if 'BandWidth' in df.columns else 1.0
    is_strong_signal = any(k in lvl for k in ["中", "強"])
    has_squeezed_5d = bw_5d_min < 0.05

    squeeze_breakout = "—"
    if is_strong_signal and has_squeezed_5d:
        if last_buy:
            squeeze_breakout = "▲ 突破"
        elif last_sell:
            squeeze_breakout = "▼ 跌破"
            
    m1, m2, m3, m4, m5, m6, m7 = st.columns(7)
    m1.metric("最新股價", f"{curr:.2f}",f"{change_pct:+.2f}%", delta_color="inverse")
    m2.metric("趨勢中心 (TL)", f"{tl_last:.2f}", f"{dist_pct:+.2f}%", delta_color="inverse")
    m3.metric("目前狀態", status_label)
    m4.metric("K線訊號", icon)
    m5.metric("擠壓訊號", squeeze_breakout)
    m6.metric("趨勢斜率", f"{slope:.2f}", help="正值代表長期趨勢向上")
    m7.metric("VIX 恐慌指數", f"{vix_val:.2f}", vix_status, delta_color="off", help="超過60代表極度恐慌")
    _quote_info = df.attrs.get("quote_info") or {
        "datetime": pd.Timestamp(df.index[-1]).strftime("%Y-%m-%d"),
        "kind": "收盤", "source": "Yahoo Finance"}
    st.caption(
        f"取價時間：{_quote_info.get('datetime', '')}"
        f"（{_quote_info.get('kind', '收盤')}・{_quote_info.get('source', '')}）")

    # --- 7. 切換按鈕 ---
    st.divider()
    show_detailed_metrics = st.toggle("顯示詳細指標", value=False)
    
    if show_detailed_metrics:
        with st.spinner('🔍 深度掃描中...'):
            data_pack = get_full_stock_data(ticker_input)
        
        if data_pack:
            info = data_pack['info']
            shares = data_pack['shares']
         
            f_score = calc_fundamental_score_safe(info)
            cagr_3y = calc_eps_cagr_safe(data_pack['df_inc'], shares, 3)
            ann_eps, ann_y, q_eps, q_y, q_n = get_latest_eps_safe(
                data_pack['df_inc'], 
                data_pack['df_q_inc'], 
                shares
            )
            
            st.markdown("### 📈 技術面")
            t_row = st.columns(6)
            
            c_rsi = df['RSI14'].iloc[-1]
            rsi_status = "🔥 超買" if c_rsi > 70 else ("❄️ 超跌" if c_rsi < 30 else "⚖️ 中性")
            t_row[0].metric("RSI (14)", f"{c_rsi:.1f}", rsi_status, delta_color="off")
    
            macd_delta = df['MACD'].iloc[-1] - df['Signal'].iloc[-1]
            t_row[1].metric("MACD 趨勢", f"{df['MACD'].iloc[-1]:.2f}", "📈 金叉" if macd_delta > 0 else "📉 死叉", delta_color="off")
            
            c_bias = df['BIAS'].iloc[-1]
            t_row[2].metric("月線乖離 (BIAS)", f"{c_bias:+.2f}%", "⚠️ 乖離大" if abs(c_bias) > 5 else "✅ 穩定", delta_color="off")
            
            curr_p = df['Close'].iloc[-1]
            ma60_last = df['MA60'].iloc[-1]
            t_row[3].metric("季線支撐 (MA60)", f"{ma60_last:.1f}", "🚀 站上季線" if curr_p > ma60_last else "🩸 跌破季線", delta_color="off")
            
            r2_status = "🎯 趨勢極準" if r_squared > 0.8 else ("✅ 具參考性" if r_squared > 0.5 else "❓ 參考性低")
            t_row[4].metric("決定係數 (R²)", f"{r_squared:.2f}", r2_status, delta_color="off",help="數值越接近 1，代表五線譜趨勢線對股價的解釋力越強")
            
            res_score = calc_resonance_score(df)
            res_label = (
                "🟢 強烈偏多" if res_score >= 80 else
                "🟡 偏多" if res_score >= 60 else
                "⚪ 中性" if res_score >= 40 else
                "🟠 偏弱" if res_score >= 20 else
                "🔴 高風險"
            )
            t_row[5].metric("多指標共振分數", f"{res_score}/100", res_label, delta_color="off")
            
            st.write("")
            st.markdown("### 📊 基本面")
            f1 = st.columns(6)
            f2 = st.columns(6)
    
            f1[0].metric("ROE", f"{info.get('returnOnEquity',0)*100:.2f}%" if info.get('returnOnEquity') else "N/A",help="股東權益報酬率")
            f1[1].metric("ROA", f"{info.get('returnOnAssets',0)*100:.2f}%" if info.get('returnOnAssets') else "N/A",help="資產報酬率")
            f1[2].metric("毛利率", f"{info.get('grossMargins',0)*100:.2f}%" if info.get('grossMargins') else "N/A")
            f1[3].metric("營益率", f"{info.get('operatingMargins',0)*100:.2f}%" if info.get('operatingMargins') else "N/A")
            f1[4].metric("負債比", f"{info.get('debtToEquity',0):.2f}%" if info.get('debtToEquity') else "N/A")
            
            f_label = (
                "🟢 優質公司" if f_score >= 80 else
                "🟡 穩健公司" if f_score >= 60 else
                "⚪ 普通公司" if f_score >= 40 else
                "🟠 偏弱公司" if f_score >= 20 else
                "🔴 高風險"
            )
            f1[5].metric("基本面評級", f"{f_score}/100", f_label)
    
            f2[0].metric("EPS 成長率", f"{info.get('earningsQuarterlyGrowth',0)*100:.2f}%" if info.get('earningsQuarterlyGrowth') else "N/A")
            f2[1].metric("營收成長率", f"{info.get('revenueGrowth',0)*100:.2f}%" if info.get('revenueGrowth') else "N/A")
            
            fcf_y = (info.get('freeCashflow',0)/info.get('marketCap',1)*100) if info.get('freeCashflow') else None
            f2[2].metric("FCF Yield", f"{fcf_y:.2f}%" if fcf_y else "N/A",help="自由現金流殖利率")
            f2[3].metric("EPS 3Y CAGR", f"{cagr_3y:.2f}%" if cagr_3y else "N/A",help="3年EPS複合年成長率")
            f2[4].metric(f"{q_y} Q{q_n} EPS", f"{q_eps:.2f}" if q_eps else "N/A")
            f2[5].metric(f"{ann_y}年度EPS", f"{ann_eps:.2f}" if ann_eps else "N/A")  
            
            st.write("")
            st.markdown("### 💎 核心估值與籌碼面")
            v_row = st.columns(6)
    
            pe = data_pack.get("pe")
            pe_text = f"{pe:.2f}" if pe else "N/A"
            v_row[0].metric("本益比 (PE)", pe_text)
    
            peg = data_pack.get("peg")
            peg_status = "✅ 便宜" if peg and peg < 1 else ("⚠️ 偏貴" if peg and peg > 2 else None)
            v_row[1].metric("本益成長比 (PEG)", f"{peg:.2f}" if peg else "N/A", peg_status, help="PEG < 1 通常代表股價相對於成長性較便宜")
    
            ps = data_pack.get("ps")
            v_row[2].metric("股價營收比 (PS)", f"{ps:.2f}" if ps else "N/A",help="通常 P/S 低於0.75具吸引力，高於1.5需避開，高於3可能被高估")
    
            nm = data_pack.get("net_margin")
            v_row[3].metric("淨利率 (NM)", f"{nm*100:.2f}%" if nm else "N/A")
    
            ins = data_pack.get("ins_held")
            v_row[4].metric("法人持股比例", f"{ins*100:.1f}%" if ins else "N/A", help="比例越高，代表受大資金青睞")
    
            sr = data_pack.get("short_ratio")
            sr_status = "🔥 易軋空" if sr and sr > 0.1 else None 
            v_row[5].metric("空單餘額比", f"{sr*100:.1f}%" if sr else "N/A", sr_status, help="空單比例過高時，若利多出現易引發軋空行情")
        st.write("")
    
    view_mode = st.radio("分析視圖", ["樂活五線譜", "樂活通道", "K線指標", "KD指標", "布林通道", "成交量"], horizontal=True, label_visibility="collapsed")

    col_sub1, col_sub2 = st.columns([1, 4])
    with col_sub1: show_sub_chart = st.toggle("開啟副圖", value=False)
    # 修改：在副圖選單中加入 BandWidth 指標
    with col_sub2: sub_mode = st.selectbox("選擇副圖指標", ["KD指標", "成交量", "RSI", "MACD", "BandWidth"], label_visibility="collapsed")

    # --- 8. 繪圖核心 ---
    if show_sub_chart:
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.05, row_heights=[0.7, 0.3])
    else:
        fig = go.Figure()
    
    if view_mode == "樂活五線譜":
        fig.add_trace(go.Scatter(x=df['Date'], y=df['Close'], line=dict(color='#F08C8C', width=2), name="收盤價", hovertemplate='%{y:.1f}'))
        for col, hex_color, name_tag, line_style in lines_config:
            fig.add_trace(go.Scatter(x=df['Date'], y=df[col], line=dict(color=hex_color, dash=line_style, width=1.5), name=name_tag, hovertemplate='%{y:.1f}'))
            last_val = df[col].iloc[-1]
            fig.add_annotation(x=df['Date'].iloc[-1], y=last_val, text=f"<b>{last_val:.1f}</b>", showarrow=False, xanchor="left", xshift=10, font=dict(color=hex_color, size=13))

    elif view_mode == "樂活通道":
        fig.add_trace(go.Scatter(x=df['Date'], y=df['Close'], line=dict(color='#F08C8C', width=2), name="收盤價", hovertemplate='%{y:.1f}'))
        
        h_lines_config = [ 
            ('H_TL+1SD', '#FFBD03', '通道上軌', 'dash'), 
            ('H_TL', '#FFFFFF', '趨勢中軸', 'solid'), 
            ('H_TL-1SD', '#0096FF', '通道下軌', 'dash'), 
        ]
        
        for col, hex_color, name_tag, line_style in h_lines_config:
            if col in df.columns:
                fig.add_trace(go.Scatter(
                    x=df['Date'], y=df[col], 
                    line=dict(color=hex_color, dash=line_style, width=1.5), 
                    name=name_tag,
                    hovertemplate='%{y:.1f}'
                ))
                
                last_val = df[col].iloc[-1]
                if not np.isnan(last_val):
                    fig.add_annotation(
                        x=df['Date'].iloc[-1], y=last_val,
                        text=f"<b>{last_val:.1f}</b>",
                        showarrow=False, xanchor="left", xshift=10,
                        font=dict(color=hex_color, size=12),
                        bgcolor="rgba(0,0,0,0.6)"
                    )
    elif view_mode == "K線指標":
        fig.add_trace(go.Candlestick(
            x=df['Date'],
            open=df['Open'].apply(lambda x: round(x, 1)), 
            high=df['High'].apply(lambda x: round(x, 1)),
            low=df['Low'].apply(lambda x: round(x, 1)), 
            close=df['Close'].apply(lambda x: round(x, 1)),
            name="",
            increasing_line_color='#FF3131', 
            decreasing_line_color='#00FF00'  
        ))
        fig.add_trace(
            go.Scatter(
                x=df['Date'],
                y=df['Close'],
                mode='markers',
                marker=dict(
                    size=40,
                    color='rgba(0,0,0,0)',
                ),
                hovertemplate='<extra></extra>',
                showlegend=False
            )
        )
        offset = (df['High'] - df['Low']).mean() * 0.3
        
        df['buy_y']  = df['Low']  - offset
        df['sell_y'] = df['High'] + offset
        
        buy_plot_df = df[
            (df['buy_signal']) &
            (df['buy_level'].isin(buy_levels_to_show))
        ]
        
        sell_plot_df = df[
            (df['sell_signal']) &
            (df['sell_level'].isin(sell_levels_to_show))
        ]

        fig.add_trace(
            go.Scatter(
                x=buy_plot_df['Date'],
                y=buy_plot_df['buy_y'],
                mode='markers',
                marker=dict(
                    symbol='triangle-up',
                    size=buy_plot_df['buy_level'].map({'弱': 10,'中': 12, '強': 18}),
                    color=buy_plot_df['buy_level'].map({'弱': '#FFD700','中': '#FFD700', '強': '#00FF7F'}),
                    opacity=1.0,
                    line=dict(width=1, color='black')
                ),
                name='Buy Signal',
                hovertext=buy_plot_df['buy_level'],
                hoverinfo='text'
            )
        )

        fig.add_trace(
            go.Scatter(
                x=sell_plot_df['Date'],
                y=sell_plot_df['sell_y'],
                mode='markers',
                marker=dict(
                    symbol='triangle-down',
                    size=sell_plot_df['sell_level'].map({'弱': 10,'中': 12, '強': 18}),
                    color=sell_plot_df['sell_level'].map({'弱': '#FFA500','中': '#FFA500', '強': '#FF3333'}),
                    opacity=1.0,
                    line=dict(width=1, color='black')
                ),
                name='Sell Signal',
                hovertext=sell_plot_df['sell_level'],
                hoverinfo='text'
            )
        )

        ma_periods = df.attrs.get('ma_periods', [])
        ma_colors = ['#FDDD42', '#87DCF6', '#C29ACF', '#F3524F', '#009B3A', '#FF66CC']

        ma_list = [
            (f'MA{p}', ma_colors[i % len(ma_colors)], f'{p}MA')
            for i, p in enumerate(ma_periods)
        ]

        for col, color, name in ma_list:
            if col in df.columns:
                fig.add_trace(go.Scatter(x=df['Date'], y=df[col], name=name, line=dict(color=color, width=1.2), hovertemplate='%{y:.1f}'))
        
        fig.update_layout(xaxis_rangeslider_visible=False)

    elif view_mode == "KD指標":
        fig.add_trace(go.Scatter(x=df['Date'], y=df['K'], name="K", line=dict(color='#FF3131', width=2), hovertemplate='%{y:.1f}'))
        fig.add_trace(go.Scatter(x=df['Date'], y=df['D'], name="D", line=dict(color='#0096FF', width=2), hovertemplate='%{y:.1f}'))
        fig.add_hline(y=80, line_dash="dot", line_color="rgba(255,255,255,0.3)")
        fig.add_hline(y=20, line_dash="dot", line_color="rgba(255,255,255,0.3)")

    elif view_mode == "布林通道":
        fig.add_trace(go.Scatter(x=df['Date'], y=df['Close'], name="收盤價", line=dict(color='#F08C8C', width=2), hovertemplate='%{y:.1f}'))
        fig.add_trace(go.Scatter(x=df['Date'], y=df['BB_up'], name="上軌", line=dict(color='#FF3131', dash='dash'), hovertemplate='%{y:.1f}'))
        fig.add_trace(go.Scatter(x=df['Date'], y=df['MA20'], name="20MA", line=dict(color='#FFBD03'), hovertemplate='%{y:.1f}'))
        fig.add_trace(go.Scatter(x=df['Date'], y=df['BB_low'], name="下軌", line=dict(color='#00FF00', dash='dash'), hovertemplate='%{y:.1f}'))

    elif view_mode == "成交量":
        _vol_name = "成交量"
        bar_colors = ['#FF3131' if c > o else '#00FF00' for o, c in zip(df['Open'], df['Close'])]
        fig.add_trace(go.Bar(x=df['Date'], y=df['Volume'], marker_color=bar_colors, name=_vol_name if view_mode == "成交量" else "成交量", hovertemplate='%{y:.0f}'))

    if view_mode not in ["成交量", "KD指標"]:
        fig.add_hline(y=curr, line_dash="dot", line_color="#FFFFFF", line_width=2)
        fig.add_annotation(x=df['Date'].iloc[-1], y=curr, text=f"現價: {curr:.2f}", showarrow=False, xanchor="left", xshift=10, yshift=15, font=dict(color="#FFFFFF", size=14, family="Arial Black"))

    # 副圖繪製邏輯
    if show_sub_chart:
        if sub_mode == "KD指標":
            fig.add_trace(go.Scatter(x=df['Date'], y=df['K'], name="K", line=dict(color='#FF3131'), hovertemplate='%{y:.1f}'), row=2, col=1)
            fig.add_trace(go.Scatter(x=df['Date'], y=df['D'], name="D", line=dict(color='#0096FF'), hovertemplate='%{y:.1f}'), row=2, col=1)
        elif sub_mode == "成交量":
            _vol_name = "成交量"
            v_colors = ['#FF3131' if c > o else '#00FF00' for o, c in zip(df['Open'], df['Close'])]
            fig.add_trace(go.Bar(x=df['Date'], y=df['Volume'], marker_color=v_colors, name=_vol_name, hovertemplate='%{y:.0f}'), row=2, col=1)
        elif sub_mode == "RSI":
            rsi_periods = df.attrs.get('rsi_periods', [])
            for p, color in zip(rsi_periods, ['#00BFFF', '#E066FF']):
                fig.add_trace(
                    go.Scatter(
                        x=df['Date'],
                        y=df[f'RSI{p}'],
                        name=f'RSI{p}',
                        line=dict(color=color, width=1.5),
                        hovertemplate='%{y:.2f}'
                    ),
                    row=2, col=1
                )
        elif sub_mode == "MACD":
            m_diff = df['MACD'] - df['Signal']
            m_colors = ['#FF3131' if v > 0 else '#00FF00' for v in m_diff]
            fig.add_trace(go.Bar(x=df['Date'], y=m_diff, marker_color=m_colors, name="柱狀圖", hovertemplate='%{y:.2f}'), row=2, col=1)
            fig.add_trace(go.Scatter(x=df['Date'], y=df['MACD'], line=dict(color='#00BFFF'), name="MACD", hovertemplate='%{y:.2f}'), row=2, col=1)
            fig.add_trace(go.Scatter(x=df['Date'], y=df['Signal'], line=dict(color='#E066FF'), name="Signal", hovertemplate='%{y:.2f}'), row=2, col=1)
        # 新增：BandWidth 副圖繪製
        elif sub_mode == "BandWidth":
            fig.add_trace(
                go.Scatter(
                    x=df['Date'], 
                    y=df['BandWidth'], 
                    name="BandWidth", 
                    line=dict(color='#FFD700', width=1.5), 
                    hovertemplate='%{y:.4f}'
                ), 
                row=2, col=1
            )

    if time_frame == "日":
        dt_all = pd.date_range(
            start=df['Date'].min(),
            end=df['Date'].max(),
            freq='D'
        )
        dt_breaks = dt_all.difference(df['Date'])
    
        fig.update_xaxes(
            rangebreaks=[
                dict(bounds=["sat", "mon"]),        
                dict(values=dt_breaks.tolist())     
            ]
        )
    else:
        fig.update_xaxes(rangebreaks=[])

    fig.update_layout(
        height=800 if show_sub_chart else 650,
        plot_bgcolor='#0E1117', paper_bgcolor='#0E1117',
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#1E1E1E", font_size=12),
        showlegend=False, 
        margin=dict(l=10, r=100, t=10, b=10),
        
        xaxis=dict(
            showspikes=True, 
            spikemode="across", 
            spikethickness=1,
            spikecolor="white", 
            spikedash="solid",   
        ),
        yaxis=dict(
            showspikes=True,
            spikemode="across", 
            spikethickness=1,
            spikecolor="white", 
            spikedash="dot",    
            spikesnap="data",   
        )
    )    

    if show_sub_chart:
        fig.update_layout(
            xaxis2=dict(
                showspikes=True, 
                spikemode="across", 
                spikethickness=1,
                spikecolor="white", 
                spikedash="solid"   
            )
        )
    st.plotly_chart(fig, width="stretch")

    if st.toggle("顯示個股判讀卡", value=False,
                 key="main_stock_card_toggle"):
        # 主畫面已是日K 3.5 年時，其 df/斜率/型態與判讀卡原取價
        # 參數完全相同，直接重用不重抓；週/月K或年數不同時判讀卡
        # 自行以日K 3.5 年取價（定義不變）
        if time_frame == "日" and years_input == 3.5:
            _render_main_stock_card(ticker_input, stock_name,
                                    use_adjusted_price, use_k_now,
                                    main_df=df, main_slope=slope,
                                    main_patterns=patterns)
        else:
            _render_main_stock_card(ticker_input, stock_name,
                                    use_adjusted_price, use_k_now)

# ==================================================
# 二、Watchlist「共振排行榜」（全收藏掃描）
# ==================================================
st.divider()
if st.button("🏆 Watchlist 共振排行榜"):
    resonance_rows = []
    _quotes, _info = fetch_watchlist_intraday(
        st.session_state.watchlist_dict, use_adjusted_price)
    _applied = 0
    for ticker, name in st.session_state.watchlist_dict.items():
        _q = _quotes.get(ticker)
        res = get_stock_data(
            ticker, years_input, time_frame, use_adjusted_price,
            use_k_now if not ticker.endswith((".TW", ".TWO")) else False,
            intraday_quote=_q)
        if res and _q:
            _applied += 1
        if not res:
            continue
        
        tdf, trend_info = res
        if trend_info is None or len(tdf) < 50:
            continue
        
        slope = trend_info[0]
        score = calc_resonance_score(tdf)
        score_V2 = calc_resonance_score_V2(tdf)
        patterns = detect_market_pattern(tdf, slope)
        stable_pattern = update_pattern_history(ticker, patterns)
        
        curr_price = float(tdf['Close'].iloc[-1])
        tl_last = tdf['TL'].iloc[-1]
        dist_pct = ((curr_price - tl_last) / tl_last) * 100

        # --- 帶寬擠壓與回測 5 天判斷 ---
        bw_val = tdf['BandWidth'].iloc[-1] if 'BandWidth' in tdf.columns else 0.0
        
        if bw_val > 0:
            bw_squeeze = f"⚡ {bw_val*100:.1f}%" if bw_val < 0.04 else f"{bw_val*100:.1f}%"
        else:
            bw_squeeze = "—"

        last_buy  = bool(tdf['buy_signal'].iloc[-1])
        last_sell = bool(tdf['sell_signal'].iloc[-1])
        icon = "—"
        lvl = ""

        if last_buy:
            lvl = str(tdf['buy_level'].iloc[-1])
            icon = f"🔸 {lvl}"
        elif last_sell:
            lvl = str(tdf['sell_level'].iloc[-1])
            icon = f"🔹 {lvl}"

        # --- 修正：擠壓突破 / 跌破 判斷 ---
        bw_5d_min = tdf['BandWidth'].tail(5).min() if 'BandWidth' in tdf.columns else 1.0
        is_strong_signal = any(k in lvl for k in ["中", "強"])
        has_squeezed_5d = bw_5d_min < 0.05

        squeeze_breakout = "—"
        if is_strong_signal and has_squeezed_5d:
            if last_buy:
                squeeze_breakout = "🔥 突破"
            elif last_sell:
                squeeze_breakout = "❄️ 跌破"

        resonance_rows.append({
            "代號": ticker,
            "名稱": name,
            "共振分數": score,
            "共振分數V2": f"{score_V2:.1f}",
            "K線訊號": icon,
            "帶寬擠壓": bw_squeeze,
            "擠壓訊號": squeeze_breakout,  
            "狀態": score_label(score),
            "最新價格": f"{curr_price:.1f}",
            "偏離 TL": f"{dist_pct:+.1f}%",
            "AI 市場型態": stable_pattern,
        })
    
    _info["applied"] = _applied
    render_watchlist_intraday_caption(_info)
    if resonance_rows:
        df_rank = pd.DataFrame(resonance_rows)
        df_rank = df_rank.sort_values("共振分數", ascending=False)
    
        st.dataframe(
            df_rank,
            width="stretch",
            hide_index=True,
            column_config={
                "代號": st.column_config.TextColumn(width="small"),
                "名稱": st.column_config.TextColumn(width="small"),
                "共振分數": st.column_config.NumberColumn(width="small"),
                "共振分數V2": st.column_config.NumberColumn(width="small"),
                "K線訊號": st.column_config.TextColumn(width="small"),
                "帶寬擠壓": st.column_config.TextColumn(width="small"),
                "擠壓訊號": st.column_config.TextColumn(width="small"),
                "狀態": st.column_config.TextColumn(width="small"),
                "最新價格": st.column_config.TextColumn(width="small"),
                "偏離 TL": st.column_config.TextColumn(width="small"),
                "AI 市場型態": st.column_config.TextColumn(),
            }
        )
    else:
        st.info("目前收藏清單中沒有可計算共振分數的股票。")

# --- 9. 掃描 ---
st.divider()
if st.button("🔄 開始掃描所有標的狀態"):
    summary = []
    _quotes, _info = fetch_watchlist_intraday(
        st.session_state.watchlist_dict, use_adjusted_price)
    _applied = 0
    for t, name in st.session_state.watchlist_dict.items():
        _q = _quotes.get(t)
        res = get_stock_data(
            t, years_input, time_frame, use_adjusted_price,
            use_k_now if not t.endswith((".TW", ".TWO")) else False,
            intraday_quote=_q)
        if res and _q:
            _applied += 1
        if res:
            tdf, _ = res; p = float(tdf['Close'].iloc[-1]); t_tl = tdf['TL'].iloc[-1]
            if p > tdf['TL+2SD'].iloc[-1]: pos = "🔴 天價"
            elif p > tdf['TL+1SD'].iloc[-1]: pos = "🟠 偏高"
            elif p > tdf['TL-1SD'].iloc[-1]: pos = "⚪ 合理"
            elif p > tdf['TL-2SD'].iloc[-1]: pos = "🔵 偏低"
            elif p < tdf['TL-2SD'].iloc[-1]: pos = "🟢 特價"
            else: pos = "—"

            # --- 帶寬擠壓與回測 5 天判斷 ---
            bw_val = tdf['BandWidth'].iloc[-1] if 'BandWidth' in tdf.columns else 0.0
            if bw_val > 0:
                bw_squeeze = f"⚡ {bw_val*100:.1f}%" if bw_val < 0.04 else f"{bw_val*100:.1f}%"
            else:
                bw_squeeze = "—"
                
            last_buy  = bool(tdf['buy_signal'].iloc[-1])
            last_sell = bool(tdf['sell_signal'].iloc[-1])
            icon = "—"
            lvl = ""

            if last_buy:
                lvl = str(tdf['buy_level'].iloc[-1])
                icon = f"🔸 {lvl}"
            elif last_sell:
                lvl = str(tdf['sell_level'].iloc[-1])
                icon = f"🔹 {lvl}"
                
            # --- 修正：擠壓突破 / 跌破 判斷 ---
            bw_5d_min = tdf['BandWidth'].tail(5).min() if 'BandWidth' in tdf.columns else 1.0
            is_strong_signal = any(k in lvl for k in ["中", "強"])
            has_squeezed_5d = bw_5d_min < 0.05

            squeeze_breakout = "—"
            if is_strong_signal and has_squeezed_5d:
                if last_buy:
                    squeeze_breakout = "🔥 突破"
                elif last_sell:
                    squeeze_breakout = "❄️ 跌破"

            summary.append({
                "代號": t,
                "名稱": resolve_stock_name(t, name),
                "最新價格": f"{p:.1f}" if np.isfinite(p) else "—",
                "偏離中心線": (f"{((p - t_tl) / t_tl) * 100:+.1f}%"
                               if np.isfinite(p) and np.isfinite(t_tl) and t_tl else "—"),
                "位階狀態": pos,
                "K線訊號": icon,
                "帶寬擠壓": bw_squeeze,
                "擠壓訊號": squeeze_breakout
            })
    _info["applied"] = _applied
    render_watchlist_intraday_caption(_info)
    if summary: st.table(pd.DataFrame(summary))

if st.button("🔍 多指標雷達掃描"):
    with st.spinner("正在計算 RSI/MACD/MA/BIAS 共振訊號..."):
        _quotes, _info = fetch_watchlist_intraday(
            st.session_state.watchlist_dict, use_adjusted_price)
        adv_alerts, _applied = check_advanced_alerts(
            st.session_state.watchlist_dict, years_input,
            intraday_quotes=_quotes,
            use_adjusted_price=use_adjusted_price, use_k_now=use_k_now)
        _info["applied"] = _applied
        render_watchlist_intraday_caption(_info)

        if adv_alerts:
            st.write("### 🔔 即時策略警示")
            for alert in adv_alerts:
                if alert['type'] == "BUY":
                    st.success(f"✅ **買進建議：{alert['name']}** ({alert['reason']})")
                else:
                    st.error(f"⚠️ **減碼建議：{alert['name']}** ({alert['reason']})")
        else:
            st.info("目前沒有標的符合共振條件。")

# ==================================================
# 二之二、突破提醒（追蹤清單最近 5 個交易日的新鮮突破）
# ==================================================
st.divider()


if st.button("🚨 掃描突破提醒"):
    _items = tuple(sorted(st.session_state.watchlist_dict.items()))
    with st.spinner("正在掃描追蹤清單的突破訊號..."):
        # 盤中以即時價判斷（鉅亨 cnyes 為主、MIS 補漏），不快取確保即時
        _alerts, _stats = scan_breakout_alerts(dict(_items))
    st.session_state.breakout_alerts = _alerts
    st.session_state.breakout_stats = _stats
    st.session_state.breakout_watchlist_items = _items

if "breakout_alerts" in st.session_state:
    _alerts = st.session_state.breakout_alerts
    _stats = st.session_state.get("breakout_stats", {})
    if st.session_state.get("breakout_watchlist_items") != tuple(
            sorted(st.session_state.watchlist_dict.items())):
        st.caption("⚠️ 追蹤清單已變更，以下為變更前的掃描結果，請重新掃描。")
    st.caption(
        f"掃描涵蓋 {_stats.get('total', 0)} 檔、成功 {_stats.get('ok', 0)} 檔、"
        f"失敗 {_stats.get('failed', 0)} 檔｜資料日期 {_stats.get('data_date') or '—'}"
    )
    if _stats.get("intraday_applied"):
        st.caption(
            f"⚡ 盤中即時價判斷｜報價時間 {_stats.get('trade_date')} "
            f"{_stats.get('quote_time') or ''}（{_stats.get('source')}，"
            f"套用 {_stats['intraday_applied']} 檔）；"
            "成交量為實際量；量比以累計量估算全日量，僅供參考。"
        )
    elif _stats.get("message"):
        st.caption(_stats["message"])
    _breakouts = [a for a in _alerts if a["訊號"]]
    _warnings = [a for a in _alerts if a["警示訊號"]]
    for a in _breakouts:
        st.success(
            f"🚀 **{a['代號']} {a['名稱']}**（現價 {a['現價']}，強度 {a['強度標籤']}）："
            f"{'、'.join(a['訊號'])}"
        )
    for a in _warnings:
        st.warning(
            f"⚠️ **{a['代號']} {a['名稱']}**（現價 {a['現價']}）："
            f"{'、'.join(a['警示訊號'])}"
        )
    if _alerts:
        st.dataframe(
            pd.DataFrame([
                {
                    "代號": a["代號"],
                    "名稱": a["名稱"],
                    "現價": a["現價"],
                    "強度": a["強度標籤"],
                    "訊號": "、".join(
                        a["訊號"] + [f"⚠️ {w}" for w in a["警示訊號"]]),
                    "距季線%": a["距季線%"],
                    "量比": a["今日量比"] if a["今日量比"] is not None else "—",
                    "資料日期": a["資料日期"],
                }
                for a in _alerts
            ]),
            width="stretch",
            hide_index=True,
        )
    else:
        st.info("最近 5 個交易日，追蹤清單沒有新的突破或跌破季線訊號。")

# ==================================================
# 三、低基期長期盤整篩選 + 準備起漲
# ==================================================
st.divider()
st.markdown("## 🔎 低基期盤整篩選")
st.caption(
    "找出「低基期 + 長期盤整」的股票，再以準備起漲分數（站上季線/年線、均線排列、"
    "量增、接近/突破近60日高點、RSI、MACD）進一步篩選。"
)


class _IncompleteUniverse(Exception):
    """清單不完整時攜帶已抓到的部分清單與狀態，避免進 24 小時長快取。"""

    def __init__(self, stocks, status):
        super().__init__(status.get("message", "清單不完整"))
        self.stocks = stocks
        self.status = status


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def _cached_stock_list():
    """完整清單（上市+上櫃、>=1800 檔）才進 24 小時快取；
    不完整時拋例外（cache_data 不快取例外），由 _get_stock_list 短暫保留。"""
    stocks, status = fetch_tw_stock_list_with_status()
    if not status["complete"]:
        raise _IncompleteUniverse(stocks, status)
    return stocks


def _get_stock_list():
    """回傳 (stocks, status)。完整清單走 24 小時快取；
    不完整結果只在 session 保留 2 分鐘（避免連點重抓），
    之後重新抓取，不會被長快取污染後續掃描。"""
    _short = st.session_state.get("_incomplete_universe")
    if _short and time.time() - _short["at"] < 120:
        return _short["stocks"], _short["status"]
    try:
        stocks = _cached_stock_list()
        st.session_state.pop("_incomplete_universe", None)
        return stocks, universe_status(stocks)
    except _IncompleteUniverse as e:
        st.session_state["_incomplete_universe"] = {
            "at": time.time(), "stocks": e.stocks, "status": e.status}
        return e.stocks, e.status


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def _cached_history_chunk(stock_tuples, years, auto_adjust=False,
                          cache_version="v1.13-intraday"):
    """歷史 K 線分塊快取 6 小時（跨使用者共用，修剪後存放）。
    盤中掃描只疊加即時價重算指標，不用重抓全市場歷史；
    cache_version：歷史欄位/修剪方式變更時改版號，避免用到舊快取。"""
    histories = {}
    tickers = [t for _, _, t, _, _ in stock_tuples]
    for start in range(0, len(tickers), 100):
        sub = tickers[start : start + 100]
        try:
            part = download_history_batch(
                sub, years, auto_adjust=auto_adjust)
        except Exception:
            part = {}
        for ticker, df in part.items():
            histories[ticker] = trim_history(df, years)
        if start + 100 < len(tickers):
            time.sleep(0.5)
    return histories


@st.cache_data(ttl=120, show_spinner=False)
def _cached_intraday_quotes(stock_tuples):
    """盤中即時價短快取 2 分鐘（鉅亨 cnyes 為主、MIS 補漏）。"""
    stock_list = [
        {"code": c, "name": n, "ticker": t, "market": m, "industry": i}
        for c, n, t, m, i in stock_tuples
    ]
    return fetch_intraday_quotes(stock_list)


def _intraday_decision(stock_tuples, enabled, adjusted=False):
    """
    決定本次掃描是否套用盤中即時價。回傳 (quotes 或 None, info dict)。
    info：{applied, quote_time, trade_date, message}
    非盤中/假日/抓取不足/還原股價模式：退回收盤掃描並在 message 說明。
    """
    info = {"applied": False, "quote_time": None, "trade_date": None,
            "message": "", "source": ""}
    if not enabled:
        return None, info
    if adjusted:
        info["message"] = "還原股價模式與盤中即時價（未還原）不一致，本次退回收盤掃描。"
        return None, info
    if not is_market_open():
        info["message"] = "目前非盤中交易時段（09:00–13:30），本次以收盤價掃描。"
        return None, info
    try:
        quotes, meta = _cached_intraday_quotes(stock_tuples)
    except Exception:
        info["message"] = "盤中即時價抓取失敗，本次退回收盤掃描。"
        return None, info
    today = taipei_now().strftime("%Y-%m-%d")
    if meta.get("trade_date") != today:
        info["message"] = "今日尚無盤中報價（可能為休市日），本次以收盤價掃描。"
        return None, info
    if meta.get("ok", 0) < len(stock_tuples) * 0.5:
        info["message"] = "盤中即時價取得檔數不足，本次退回收盤掃描。"
        return None, info
    info.update(applied=True, quote_time=meta.get("quote_time"),
                trade_date=meta.get("trade_date"),
                source=meta.get("source", ""))
    return quotes, info


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def _cached_backtest_chunk(stock_tuples, years, auto_adjust, thresholds_tuple):
    """起漲分數回測分塊快取 24 小時；thresholds_tuple 為可雜湊的門檻組合。"""
    stock_list = [
        {"code": c, "name": n, "ticker": t, "market": m, "industry": i}
        for c, n, t, m, i in stock_tuples
    ]
    keys = ("max_pos", "max_amp", "max_vol", "min_avg_vol",
            "exclude_financial", "exclude_breakdown")
    thresholds = dict(zip(keys, thresholds_tuple))
    return backtest_stocks(
        stock_list, years, thresholds, auto_adjust=auto_adjust
    )


def _load_ticker_into_analysis(ticker):
    st.session_state.ticker_input_widget = ticker


def _add_ticker_to_watchlist(ticker, name):
    st.session_state.watchlist_dict[ticker] = name
    save_watchlist_to_google(username, st.session_state.watchlist_dict)


def _render_pick_buttons(df, key_prefix, option_labels, card_source_df=None):
    """選股下拉 + 載入分析 / 加入追蹤按鈕（比照低基期與強勢突破掃描）。

    df 需含「代號」「名稱」「ticker」欄；option_labels 與 df 列對應。
    key_prefix 區分不同清單，避免 widget key 衝突。
    選股下方共用顯示個股判讀卡；card_source_df 提供完整 metrics 時
    （如掉出榜追蹤表只有子集欄位）以代號查完整列，追蹤欄位覆蓋其上。
    """
    if df is None or df.empty:
        return
    pick_idx = st.selectbox(
        "選擇一檔載入五線譜分析或加入追蹤",
        options=range(len(option_labels)),
        format_func=lambda i: option_labels[i],
        key=f"{key_prefix}_pick",
    )
    picked = df.iloc[pick_idx]
    btn_col1, btn_col2 = st.columns(2)
    with btn_col1:
        st.button(
            f"📈 載入 {picked['代號']} {picked['名稱']} 分析",
            on_click=_load_ticker_into_analysis,
            args=(picked["ticker"],),
            key=f"{key_prefix}_load_btn",
        )
    with btn_col2:
        _ticker = str(picked["ticker"])
        _code = str(picked["代號"])
        _already_tracked = (
            _ticker in st.session_state.watchlist_dict
            or _code in {
                str(t).split(".")[0]
                for t in st.session_state.watchlist_dict
            }
        )
        if _already_tracked:
            st.button(
                f"✅ {picked['代號']} {picked['名稱']} 已在追蹤清單",
                disabled=True,
                key=f"{key_prefix}_add_btn_disabled",
            )
        else:
            st.button(
                f"➕ 將 {picked['代號']} {picked['名稱']} 加入追蹤",
                on_click=_add_ticker_to_watchlist,
                args=(picked["ticker"], picked["名稱"]),
                key=f"{key_prefix}_add_btn",
            )
    _card_row = dict(picked)
    if card_source_df is not None and not card_source_df.empty:
        _match = card_source_df[
            card_source_df["代號"].astype(str) == str(picked["代號"])]
        if not _match.empty:
            _card_row = {**dict(_match.iloc[0]), **_card_row}
    _render_stock_card(_card_row)


# --- 每日篩選快照儲存 ---
# 有 Google Sheets secrets：存 MyWatchlist 的 screener_snapshots 分頁（跨重啟保留）。
# 沒有：只存 session，網站重啟/重新整理登入後消失（介面會註明）。
SNAPSHOT_SHEET = "screener_snapshots"
SNAPSHOT_HEADER = ["key", "data_date", "saved_at", "scope", "preset",
                   "summary", "code", "name", "score", "pos",
                   "shadow_conservative", "shadow_volume_cap",
                   "breakout", "breakout_vol"]


def _snapshots_to_rows(history):
    rows = []
    for snap in history:
        base = [snap["key"], snap["data_date"], snap.get("saved_at", ""),
                snap.get("scope", ""), snap.get("preset", ""),
                snap.get("summary", "")]
        if snap.get("items"):
            for code, item in snap["items"].items():
                def _flag(v):
                    return "" if v is None else (1 if v else 0)
                rows.append(base + [code, item.get("name", ""),
                                    item.get("score", ""), item.get("pos", ""),
                                    # app3 未同步影子追蹤：None 寫成空白，
                                    # 網站版舊值由 upsert/透傳保留
                                    "" if item.get("shadow_conservative") is None
                                    else item["shadow_conservative"],
                                    "" if item.get("shadow_volume_cap") is None
                                    else item["shadow_volume_cap"],
                                    _flag(item.get("breakout")),
                                    _flag(item.get("breakout_vol"))])
        else:  # 空名單也要留一列，否則「掉出榜」會遺失
            rows.append(base + ["", "", "", "", "", "", "", ""])
    return rows


def _rows_to_snapshots(rows):
    history = {}
    for row in rows:
        # 舊版快照 10 欄（無影子分數）/ 12 欄（無突破標記），相容讀取、缺欄為 None
        if len(row) < 10 or not row[0]:
            continue
        key, data_date = str(row[0]), str(row[1])
        snap = history.setdefault((key, data_date), {
            "key": key, "data_date": data_date, "saved_at": str(row[2]),
            "scope": str(row[3]), "preset": str(row[4]),
            "summary": str(row[5]), "items": {},
        })
        code = str(row[6]).strip()
        if code:
            def _num(v):
                try:
                    return float(v)
                except (TypeError, ValueError):
                    return None
            def _flag(v):
                s = str(v).strip()
                if s in ("1", "1.0", "True", "TRUE"):
                    return True
                if s in ("0", "0.0", "False", "FALSE"):
                    return False
                return None
            snap["items"][code] = {
                "name": str(row[7]),
                "score": _num(row[8]), "pos": _num(row[9]),
                "shadow_conservative": _num(row[10]) if len(row) > 10 else None,
                "shadow_volume_cap": _num(row[11]) if len(row) > 11 else None,
                "breakout": _flag(row[12]) if len(row) > 12 else None,
                "breakout_vol": _flag(row[13]) if len(row) > 13 else None,
            }
    return sorted(history.values(), key=lambda s: (s["key"], s["data_date"]))


def load_snapshots():
    """回傳 (history, storage_label)。Google Sheets 讀取失敗時退回 session。"""
    if has_gsheet_secrets():
        try:
            spreadsheet = get_gsheet_client().open("MyWatchlist")
            if SNAPSHOT_SHEET not in [sh.title for sh in spreadsheet.worksheets()]:
                return [], "Google Sheets"
            values = spreadsheet.worksheet(SNAPSHOT_SHEET).get_all_values()
            return _rows_to_snapshots(values[1:]), "Google Sheets"
        except Exception:
            pass
    return list(st.session_state.get("screener_snapshots", [])), "session（重啟後消失）"


def save_snapshots(history):
    """寫回全部快照歷史；回傳實際使用的儲存方式標籤。"""
    if has_gsheet_secrets():
        try:
            spreadsheet = get_gsheet_client().open("MyWatchlist")
            if SNAPSHOT_SHEET in [sh.title for sh in spreadsheet.worksheets()]:
                sheet = spreadsheet.worksheet(SNAPSHOT_SHEET)
            else:
                sheet = spreadsheet.add_worksheet(
                    title=SNAPSHOT_SHEET, rows="2000", cols=str(len(SNAPSHOT_HEADER)))
            if sheet.col_count < len(SNAPSHOT_HEADER):  # 擴欄（如突破標記）時先加寬
                sheet.resize(cols=len(SNAPSHOT_HEADER))
            sheet.clear()
            sheet.update("A1", [SNAPSHOT_HEADER] + _snapshots_to_rows(history))
            return "Google Sheets"
        except Exception as e:
            st.warning(f"快照寫入 Google Sheets 失敗，改存 session：{e}")
    st.session_state.screener_snapshots = history
    return "session（重啟後消失）"


SCR_PRESETS = {
    "保守找低基期": {
        "desc": "N=3、位置 25、振幅 50、波動 35、均量 500、排除破底、排除金融股，清單少但乾淨",
        "years": 3, "level_label": "不限",
        "max_pos": 25, "max_amp": 50, "max_vol": 35, "min_avg_vol": 500,
        "exclude_financial": True, "exclude_breakdown": True,
        "only_rising": False, "min_score": 50,
        "dividend_only": False, "exclude_risk": False, "min_amount_wan": 0,
        "breakout_only": False, "breakout_vol_confirm": False,
    },
    "平衡": {
        "desc": "N=3、位置 40、振幅 60、波動 40、均量 1000、排除破底、排除金融股、位階 TL 以下（回測優化預設）",
        "years": 3, "level_label": "TL以下",
        "max_pos": 40, "max_amp": 60, "max_vol": 40, "min_avg_vol": 1000,
        "exclude_financial": True, "exclude_breakdown": True,
        "only_rising": False, "min_score": 50,
        "dividend_only": False, "exclude_risk": False, "min_amount_wan": 0,
        "breakout_only": False, "breakout_vol_confirm": False,
    },
    "長盤整": {
        "desc": "N=5、位置 40、振幅 60、波動 40、均量 1000、排除破底、排除金融股、位階 TL 以下，入選較少但回測報酬較佳",
        "years": 5, "level_label": "TL以下",
        "max_pos": 40, "max_amp": 60, "max_vol": 40, "min_avg_vol": 1000,
        "exclude_financial": True, "exclude_breakdown": True,
        "only_rising": False, "min_score": 50,
        "dividend_only": False, "exclude_risk": False, "min_amount_wan": 0,
        "breakout_only": False, "breakout_vol_confirm": False,
    },
    "找準備起漲": {
        "desc": "N=3、位置 40、振幅 80、波動 50、均量 500、排除破底、排除金融股，只看起漲分數 50 以上",
        "years": 3, "level_label": "不限",
        "max_pos": 40, "max_amp": 80, "max_vol": 50, "min_avg_vol": 500,
        "exclude_financial": True, "exclude_breakdown": True,
        "only_rising": True, "min_score": 50,
        "dividend_only": False, "exclude_risk": False, "min_amount_wan": 0,
        "breakout_only": False, "breakout_vol_confirm": False,
    },
}
SCR_WIDGET_KEYS = {
    "years": "scr_years", "level_label": "scr_level_label",
    "max_pos": "scr_max_pos", "max_amp": "scr_max_amp", "max_vol": "scr_max_vol",
    "min_avg_vol": "scr_min_avg_vol", "exclude_financial": "scr_exclude_financial",
    "exclude_breakdown": "scr_exclude_breakdown", "only_rising": "scr_only_rising",
    "min_score": "scr_min_score", "dividend_only": "scr_dividend_only",
    "exclude_risk": "scr_exclude_risk", "min_amount_wan": "scr_min_amount_wan",
    "breakout_only": "scr_breakout_only",
    "breakout_vol_confirm": "scr_breakout_vol_confirm",
}


def _apply_scr_preset():
    preset = SCR_PRESETS.get(st.session_state.get("scr_preset"))
    if preset:  # 自訂：保留目前數值，自由細調
        for field, key in SCR_WIDGET_KEYS.items():
            st.session_state[key] = preset[field]


for _field, _key in SCR_WIDGET_KEYS.items():
    st.session_state.setdefault(_key, SCR_PRESETS["平衡"][_field])

scr_preset = st.radio(
    "篩選目的",
    list(SCR_PRESETS) + ["自訂"],
    index=1,
    horizontal=True,
    key="scr_preset",
    on_change=_apply_scr_preset,
    help="選預設模式會自動套用建議門檻（含盤整年數 N 與位階上限）；選「自訂」可自由細調下方所有設定（從目前數值開始）",
)
scr_is_custom = scr_preset == "自訂"
if scr_is_custom:
    st.caption("自訂模式：下方門檻可自由調整。")
else:
    st.caption(f"{scr_preset}：{SCR_PRESETS[scr_preset]['desc']}。想微調請切換到「自訂」。")

scr_col1, scr_col2, scr_col3 = st.columns(3)
with scr_col1:
    scr_scope = st.radio(
        "篩選範圍",
        ["全市場（上市櫃普通股）", "僅追蹤清單"],
        horizontal=False,
    )
    scr_years = st.slider("盤整年數 N（年）", 1, 10, step=1, key="scr_years", disabled=not scr_is_custom)
with scr_col2:
    scr_max_pos = st.slider("區間位置上限 %（越低越低基期）", 5, 60, step=1, key="scr_max_pos", disabled=not scr_is_custom)
    scr_max_amp = st.slider("盤整振幅上限 %", 20, 300, step=5, key="scr_max_amp", disabled=not scr_is_custom)
    scr_max_vol = st.slider("波動率上限 %（年化）", 10, 80, step=1, key="scr_max_vol", disabled=not scr_is_custom)
with scr_col3:
    scr_min_avg_vol = st.slider("最低 20 日均量（張）", 0, 5000, step=50, key="scr_min_avg_vol", disabled=not scr_is_custom)
    scr_exclude_financial = st.toggle("排除金融股", key="scr_exclude_financial", disabled=not scr_is_custom)
    scr_exclude_breakdown = st.toggle("排除破底中", key="scr_exclude_breakdown", disabled=not scr_is_custom)
    scr_adjusted = st.toggle("篩選用還原股價", value=False, help="關閉（預設）：用實際成交價看區間，與原站預設一致；開啟：除權息還原後計算，長年期較不受配息影響")
    scr_intraday = st.toggle(
        "⚡ 盤中即時價掃描", value=True, key="scr_intraday",
        help="盤中（09:00–13:30）以即時市價（鉅亨 cnyes 為主、證交所 MIS 補漏）"
             "作為今日價格重算區間位置/位階/分數/突破，現價站上前60日高點即標記"
             "「🚀 盤中突破（即時）」，不等收盤；成交量為實際量，量比以累計量估算全日量；"
             "非盤中自動退回收盤。盤中掃描不存每日快照，但會與最近一張同條件"
             "收盤快照比對進出榜",
    )

scr_col4, scr_col5 = st.columns([1, 2])
with scr_col4:
    scr_only_rising = st.toggle("只看準備起漲", key="scr_only_rising", disabled=not scr_is_custom)
    scr_level_label = st.selectbox(
        "五線譜位階上限",
        ["不限", "TL以下", "TL-1SD以下", "TL-2SD以下（特價區）"],
        key="scr_level_label",
        disabled=not scr_is_custom,
        help="依五線譜位階過濾（TL 為迴歸趨勢線，SD 為標準差）；平衡與長盤整預設 TL 以下，回測顯示報酬較佳",
    )
    scr_level_max = {"不限": None, "TL以下": 2, "TL-1SD以下": 1,
                     "TL-2SD以下（特價區）": 0}[scr_level_label]
with scr_col5:
    scr_min_score = st.slider(
        "最低準備起漲分數", 0, 100, step=5, key="scr_min_score",
        disabled=not scr_is_custom or not scr_only_rising,
    )
    scr_dividend_only = st.toggle(
        "只看有配息", key="scr_dividend_only", disabled=not scr_is_custom,
        help="最新股利年度有現金或股票股利（證交所/櫃買 OpenAPI）；回測顯示有配息組報酬明顯較佳，建議開啟",
    )
    scr_exclude_risk = st.toggle(
        "排除處置/全額交割/營收大衰退", key="scr_exclude_risk",
        disabled=not scr_is_custom,
        help="排除處置中、變更交易（全額交割）、近一月營收年減逾 30% 的股票；屬避雷，建議開啟",
    )
    scr_min_amount_wan = st.slider(
        "最低 20 日平均成交金額（萬元）", 0, 20000, step=500,
        key="scr_min_amount_wan", disabled=not scr_is_custom,
        help="0 = 不限。算法：20 日均量（張）× 1000 × 現價 ÷ 10000（近似值，非實際成交金額）",
    )
    scr_breakout_only = st.toggle(
        "🚀 只看突破確認", key="scr_breakout_only", disabled=not scr_is_custom,
        help="近 5 個交易日突破前 60 日高點且仍守住（結果表「突破確認」欄標記）；"
             "盤中即時價模式下今日現價站上即標記「🚀 盤中突破（即時）」，"
             "收盤模式標記收盤確認；回測顯示低基期股突破後報酬較佳，但事件少，"
             "定位為優先關注標記，預設不影響入選",
    )
    scr_breakout_vol_confirm = st.toggle(
        "突破需量確認（當日量 ≥ 前 20 日均量 1.2 倍）",
        key="scr_breakout_vol_confirm",
        disabled=not scr_is_custom or not scr_breakout_only,
        help="開啟「只看突破確認」後可選：再要求突破當日成交量達前 20 日均量 1.2 倍",
    )
    # 量確認僅在只看突破時生效（避免關閉只看突破後殘留狀態影響快照 key）
    scr_breakout_vol_effective = bool(scr_breakout_only and scr_breakout_vol_confirm)

if st.button("🚀 開始篩選", type="primary"):
    _universe_status = None
    if scr_scope.startswith("全市場"):
        with st.spinner("取得上市櫃股票清單中…"):
            stock_list, _universe_status = _get_stock_list()
        if not stock_list:
            st.error("無法取得股票清單（證交所/櫃買中心 OpenAPI 連線失敗），請稍後再試。")
            stock_list = []
        elif not _universe_status["complete"]:
            st.warning(f"⚠️ {_universe_status['message']}；"
                       "清單來源暫時異常，本次不存快照，請稍後重新掃描。")
    else:
        # 追蹤清單本身沒有產業資料，從上市櫃清單對照補上（快取 24 小時）
        try:
            industry_by_ticker = {
                s["ticker"]: s["industry"] for s in _get_stock_list()[0]
            }
        except Exception:
            industry_by_ticker = {}
        stock_list = [
            {
                "code": t.split(".")[0],
                "name": n,
                "ticker": t,
                "market": "追蹤清單",
                "industry": industry_by_ticker.get(t, ""),
            }
            for t, n in st.session_state.watchlist_dict.items()
            if t.endswith((".TW", ".TWO"))
        ]
        if not stock_list:
            st.warning("追蹤清單中沒有台股上市櫃股票（.TW/.TWO）。")

    if stock_list:
        stock_tuples = tuple(
            (s["code"], s["name"], s["ticker"], s["market"], s["industry"])
            for s in stock_list
        )
        # 盤中即時價：先決定是否套用（非盤中/抓取失敗自動退回收盤）
        _quotes, _intraday_info = _intraday_decision(
            stock_tuples, scr_intraday, adjusted=scr_adjusted)
        # 歷史 K 線分塊快取 6 小時：第一次全市場約需數分鐘，
        # 之後盤中重掃只抓即時價（全市場約 15 秒）+ 重算指標（數秒）
        progress_bar = st.progress(0, text=f"掃描中…共 {len(stock_list)} 檔（首次全市場約需數分鐘）")
        chunk_dfs = []
        scan_stats = {"total": len(stock_list), "ok": 0, "failed": 0,
                      "intraday_applied": 0}
        try:
            chunk_size = 200
            for start in range(0, len(stock_tuples), chunk_size):
                chunk = stock_tuples[start : start + chunk_size]
                histories = _cached_history_chunk(chunk, scr_years, scr_adjusted)
                chunk_list = [
                    {"code": c, "name": n, "ticker": tk, "market": m,
                     "industry": i}
                    for c, n, tk, m, i in chunk
                ]
                chunk_df, chunk_stats = metrics_from_histories(
                    chunk_list, histories, scr_years, intraday_quotes=_quotes)
                if not chunk_df.empty:
                    chunk_dfs.append(chunk_df)
                scan_stats["ok"] += chunk_stats["ok"]
                scan_stats["failed"] += chunk_stats["failed"]
                scan_stats["intraday_applied"] += chunk_stats["intraday_applied"]
                done = min(start + chunk_size, len(stock_tuples))
                progress_bar.progress(done / len(stock_tuples), text=f"掃描中…{done}/{len(stock_tuples)} 檔")
            metrics_df = (
                pd.concat(chunk_dfs, ignore_index=True) if chunk_dfs else pd.DataFrame()
            )
        except Exception as e:
            metrics_df = pd.DataFrame()
            scan_stats = {"total": len(stock_list), "ok": 0, "failed": len(stock_list),
                          "intraday_applied": 0}
            st.error(f"掃描失敗：{e}")
        progress_bar.empty()
        if _intraday_info["applied"] and scan_stats["intraday_applied"] == 0:
            _intraday_info = {**_intraday_info, "applied": False,
                              "message": "盤中即時價未能套用，本次以收盤價掃描。"}
        st.session_state.screener_metrics = metrics_df
        st.session_state.screener_stats = scan_stats
        st.session_state.screener_years = scr_years
        st.session_state.screener_scope = scr_scope
        st.session_state.screener_stock_tuples = stock_tuples
        st.session_state.screener_adjusted = scr_adjusted
        st.session_state.screener_intraday = _intraday_info
        st.session_state.screener_universe_status = _universe_status
        # 本次篩選完成後處理快照（在下方結果區執行，含當下門檻）；
        # 盤中即時價掃描不寫入快照，只與最近一張收盤快照比對
        st.session_state.screener_snapshot_pending = True

if "screener_metrics" in st.session_state:
    metrics_df = st.session_state.screener_metrics
    scan_stats = st.session_state.screener_stats
    used_years = st.session_state.screener_years

    if metrics_df.empty:
        st.warning("本次掃描沒有取得任何股票資料（可能被 Yahoo 限流），請稍後再試。")
    else:
        data_date = metrics_df["資料日期"].max()
        st.caption(
            f"掃描範圍：{st.session_state.screener_scope}｜盤整年數 N = {used_years} 年｜"
            f"涵蓋 {scan_stats['total']} 檔，成功 {scan_stats['ok']} 檔，"
            f"失敗/上市未滿 {used_years} 年 {scan_stats['failed']} 檔｜資料日期：{data_date}"
        )
        if used_years != scr_years:
            st.info(f"目前顯示的是 N = {used_years} 年的掃描結果；改了 N 請再按一次「開始篩選」。")
        _scr_universe = st.session_state.get("screener_universe_status") or {}
        _universe_incomplete = bool(
            _scr_universe and not _scr_universe.get("complete"))
        if _universe_incomplete:
            st.warning(f"⚠️ {_scr_universe.get('message', '清單不完整')}；"
                       "清單來源暫時異常，本次不存快照，請稍後重新掃描。")
        _scr_intraday = st.session_state.get("screener_intraday") or {}
        if _scr_intraday.get("applied"):
            st.caption(
                f"⚡ 盤中即時價掃描｜報價時間 {_scr_intraday.get('trade_date')} "
                f"{_scr_intraday.get('quote_time')}（{_scr_intraday.get('source') or '即時價'}，"
                f"套用 {scan_stats.get('intraday_applied', 0)} 檔）；"
                "🚀 盤中突破（即時）為現價站上前60日高點的即時訊號，"
                "與收盤確認分開標示；成交量為實際量，"
                "量比以累計量估算全日量，突破量確認僅供參考。"
                "盤中掃描不存快照，下方與最近一張同條件收盤快照比對。"
            )
        elif _scr_intraday.get("message"):
            st.caption(_scr_intraday["message"])

        filtered = metrics_df[
            (metrics_df["區間位置%"] <= scr_max_pos)
            & (metrics_df["盤整振幅%"] <= scr_max_amp)
            & (metrics_df["波動率%"].fillna(999) <= scr_max_vol)
            & (metrics_df["20日均量(張)"] >= scr_min_avg_vol)
        ].copy()
        if scr_exclude_financial:
            filtered = filtered[filtered["產業代碼"] != FINANCIAL_INDUSTRY_CODE]
        if scr_exclude_breakdown:
            filtered = filtered[~filtered["破底中"]]
        if scr_only_rising:
            filtered = filtered[filtered["起漲分數"] >= scr_min_score]
        if scr_level_max is not None and "位階序" in filtered.columns:
            filtered = filtered[filtered["位階序"].fillna(99) <= scr_level_max]

        # 成交金額（近似）：20 日均量(張) × 1000 × 現價，換算萬元
        filtered["20日均成交金額(萬)"] = (
            filtered["20日均量(張)"] * 1000 * filtered["現價"] / 10000
        ).round(0)
        if scr_min_amount_wan > 0:
            filtered = filtered[filtered["20日均成交金額(萬)"] >= scr_min_amount_wan]

        # 股利資訊（殖利率欄 + 只看有配息）；抓取失敗降級不擋篩選
        _div_info, _div_ok = _cached_dividend_info()
        if _div_ok:
            def _yield_of(r):
                d = _div_info.get(str(r["代號"]), {})
                if d.get("yield_pct") is not None:
                    return round(d["yield_pct"], 2)
                return round(d.get("cash", 0.0) / r["現價"] * 100, 2) if r["現價"] else None
            filtered["殖利率%"] = filtered.apply(_yield_of, axis=1)
            if scr_dividend_only:
                filtered = filtered[
                    filtered["代號"].astype(str).map(
                        lambda c: _div_info.get(c, {}).get("has_dividend", False)
                    )
                ]
        else:
            filtered["殖利率%"] = None
            if scr_dividend_only:
                st.warning("股利資料抓取失敗（證交所/櫃買 OpenAPI），本次未套用「只看有配息」過濾。")

        # 利空排除（處置/全額交割/營收大衰退）；全部來源失敗時降級
        _risk, _risk_ok = set(), False
        if scr_exclude_risk:
            _risk, _risk_ok = _cached_risk_exclusions()
            if _risk_ok:
                _before = len(filtered)
                filtered = filtered[
                    ~filtered["代號"].astype(str).isin(_risk)
                ]
                if len(filtered) < _before:
                    st.caption(f"利空排除已移除 {_before - len(filtered)} 檔（處置/全額交割/營收年減逾 30%）。")
            else:
                st.warning("利空清單抓取失敗（證交所/櫃買 OpenAPI），本次未套用利空排除。")

        # 突破確認標記（舊掃描快取無此欄時補空值；開啟只看突破需重新掃描）
        _has_breakout_cols = "突破確認旗標" in filtered.columns
        if not _has_breakout_cols:
            filtered["突破確認"] = ""
            filtered["突破確認旗標"] = False
            filtered["突破量確認旗標"] = False
            if scr_breakout_only:
                st.warning("目前是舊版掃描快取，沒有突破確認資料，請再按一次「🚀 開始篩選」。")
        else:
            filtered["突破確認"] = filtered["突破確認"].fillna("")
        if scr_breakout_only:
            _flag_col = "突破量確認旗標" if scr_breakout_vol_effective else "突破確認旗標"
            filtered = filtered[filtered[_flag_col].fillna(False).astype(bool)]

        filtered = filtered.sort_values("起漲分數", ascending=False).reset_index(drop=True)
        st.markdown(f"### 篩選結果：{len(filtered)} 檔")

        # 舊版掃描快取沒有新欄位時補上，避免表格出錯（重新篩選即有完整資料）
        if "產業" not in filtered.columns:
            filtered["產業"] = filtered["產業代碼"].apply(industry_name)
        if "五線譜位階" not in filtered.columns:
            filtered["五線譜位階"] = "—"
        # 位階顯示統一為原站狀態標籤（舊快取的區間文字也一併轉換，序號不變）
        _level_labels = {0: "🟢 特價", 1: "🔵 偏低", 2: "⚪ 合理",
                         3: "⚪ 合理", 4: "🟠 偏高", 5: "🔴 天價"}
        if "位階序" in filtered.columns:
            filtered["五線譜位階"] = filtered["位階序"].apply(
                lambda r: _level_labels.get(r, "—") if r == r and r is not None else "—"
            )
        if "偏離TL%" not in filtered.columns:
            filtered["偏離TL%"] = None

        if filtered.empty:
            st.info("沒有符合條件的股票，可放寬區間位置、振幅或均量門檻再看（不用重新掃描）。")
        else:
            display_cols = [
                "代號", "名稱", "市場", "產業", "現價",
                "區間位置%", "距N年高點%",
                "盤整振幅%", "波動率%", "20日均量(張)", "量比20/60",
                "起漲分數", "突破確認", "五線譜位階", "偏離TL%", "殖利率%", "20日均成交金額(萬)", "觸發訊號",
            ]
            st.dataframe(
                filtered[display_cols],
                width="stretch",
                hide_index=True,
                column_config={
                    "起漲分數": st.column_config.ProgressColumn(
                        "起漲分數", min_value=0, max_value=100, format="%d"
                    ),
                    "區間位置%": st.column_config.NumberColumn(format="%.1f%%"),
                    "距N年高點%": st.column_config.NumberColumn(format="%.1f%%"),
                    "盤整振幅%": st.column_config.NumberColumn(format="%.1f%%"),
                    "波動率%": st.column_config.NumberColumn(format="%.1f%%"),
                    "偏離TL%": st.column_config.NumberColumn(format="%+.1f%%"),
                    "殖利率%": st.column_config.NumberColumn(format="%.2f%%"),
                    "20日均成交金額(萬)": st.column_config.NumberColumn(format="%,.0f"),
                },
            )

            csv_bytes = filtered[display_cols + ["ticker", "資料日期"]].to_csv(
                index=False
            ).encode("utf-8-sig")
            st.download_button(
                "⬇️ 下載篩選結果 CSV",
                data=csv_bytes,
                file_name=f"low_base_screener_N{used_years}y_{data_date}.csv",
                mime="text/csv",
            )

            pick_options = [
                f"{row['代號']} {row['名稱']}（起漲分數 {row['起漲分數']}）"
                for _, row in filtered.iterrows()
            ]
            _render_pick_buttons(
                filtered.reset_index(drop=True), "scr", pick_options)

        # ---------- 每日篩選快照變化 ----------
        st.markdown("### 🗂️ 每日篩選快照變化")
        _thresholds = {
            "max_pos": scr_max_pos, "max_amp": scr_max_amp,
            "max_vol": scr_max_vol, "min_avg_vol": scr_min_avg_vol,
            "exclude_financial": scr_exclude_financial,
            "exclude_breakdown": scr_exclude_breakdown,
            "level_max": scr_level_max if scr_level_max is not None else "-",
            "dividend_only": scr_dividend_only,
            "exclude_risk": scr_exclude_risk,
            "min_amount_wan": scr_min_amount_wan,
            "breakout_only": scr_breakout_only,
            "breakout_vol_confirm": scr_breakout_vol_effective,
            # 以下供掉出榜追蹤區的掉出原因說明，不影響快照 key
            "only_rising": scr_only_rising, "min_score": scr_min_score,
            "level_label": scr_level_label,
        }
        _snap_key = make_snapshot_key(
            st.session_state.screener_scope, scr_preset, used_years,
            _thresholds, scr_only_rising, scr_min_score,
            st.session_state.get("screener_adjusted", False),
        )
        _snap_summary = (
            f"{st.session_state.screener_scope}｜{scr_preset}｜N = {used_years} 年｜"
            f"位置 ≤{scr_max_pos}%、振幅 ≤{scr_max_amp}%、波動 ≤{scr_max_vol}%、"
            f"均量 ≥{scr_min_avg_vol} 張"
            + (f"、起漲分數 ≥{scr_min_score}" if scr_only_rising else "")
            + (f"、位階 {scr_level_label}" if scr_level_max is not None else "")
            + ("、排除金融股" if scr_exclude_financial else "")
            + ("、只看有配息" if scr_dividend_only else "")
            + ("、排除利空" if scr_exclude_risk else "")
            + (f"、成交金額 ≥{scr_min_amount_wan:,} 萬" if scr_min_amount_wan > 0 else "")
            + (("、只看突破確認（量確認）" if scr_breakout_vol_effective
                else "、只看突破確認") if scr_breakout_only else "")
        )
        _current_snap = {
            "key": _snap_key, "data_date": str(data_date),
            "saved_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "scope": st.session_state.screener_scope, "preset": scr_preset,
            "summary": _snap_summary,
            "items": {
                str(row["代號"]): {
                    "name": str(row["名稱"]),
                    "score": float(row["起漲分數"]),
                    "pos": float(row["區間位置%"]),
                    # v1.9 影子追蹤未同步 app3：影子欄留空（網站版同日快照的舊值由 upsert 保留）
                    "shadow_conservative": None,
                    "shadow_volume_cap": None,
                    # 突破確認標記（影子記錄累積驗證）；舊掃描快取無此欄時為 None
                    "breakout": (
                        bool(row["突破確認旗標"]) if _has_breakout_cols else None
                    ),
                    "breakout_vol": (
                        bool(row["突破量確認旗標"]) if _has_breakout_cols else None
                    ),
                    # 盤中突破（即時）僅供本次比對顯示，不寫入收盤快照
                    "intraday_breakout": (
                        bool(row["盤中突破旗標"])
                        if "盤中突破旗標" in filtered.columns
                        and row["盤中突破旗標"] == row["盤中突破旗標"]
                        else False
                    ),
                }
                for _, row in filtered.iterrows()
            },
        }
        _history, _storage_label = load_snapshots()
        _intraday_applied = bool(
            (st.session_state.get("screener_intraday") or {}).get("applied"))
        if st.session_state.pop("screener_snapshot_pending", False):
            if _universe_incomplete:
                # 清單不完整（僅上市/僅上櫃）不寫快照，避免半套資料
                # 污染進出榜比較；下方仍與最近一張同條件快照比對
                st.caption("⚠️ 清單不完整，本次不存快照；以下進出榜為本次"
                           "不完整結果與最近一張同條件快照的比對，僅供參考。")
            elif _intraday_applied:
                # 盤中掃描不進快照（避免盤中價格污染收盤紀錄），
                # 但下方仍以本次盤中結果與最近一張同條件收盤快照比對
                st.caption("⚡ 盤中掃描不存快照；以下進出榜為盤中結果與"
                           "最近一張同條件收盤快照的比對（連續入選含本次盤中）。")
            else:
                _history = upsert_snapshot(_history, _current_snap)
                _storage_label = save_snapshots(_history)
        _diff = compare_snapshot(_history, _current_snap)
        st.caption(f"快照條件：{_snap_summary}")
        if _diff["prev_date"] is None:
            if _intraday_applied:
                st.info("目前條件下尚無收盤快照可比對；收盤後用相同條件跑一次"
                        "建立快照，之後盤中掃描就能比對進出榜。")
            else:
                st.info("這是目前條件下的第一張快照，還沒有上一次可比較；"
                        "下次（不同資料日期）用相同條件再篩選，就會顯示新進榜、掉出榜與連續入選。")
        else:
            st.markdown(
                f"與上次快照（資料日期 {_diff['prev_date']}）相比："
                f"🆕 新進榜 {len(_diff['new'])} 檔、"
                f"📉 掉出榜 {len(_diff['dropped'])} 檔、"
                f"🔁 連續入選 {len(_diff['continuing'])} 檔"
            )
            _snap_cols = st.columns(3)
            with _snap_cols[0]:
                st.markdown("**🆕 新進榜**")
                if _diff["new"]:
                    st.dataframe(
                        pd.DataFrame([{
                            "代號": r["code"], "名稱": r["name"],
                            "起漲分數": r["score"], "區間位置%": r["pos"],
                            "突破確認": ("🚀 盤中突破（即時）"
                                         if r.get("intraday_breakout")
                                         else "🚀 收盤確認" if r.get("breakout")
                                         else ""),
                        } for r in _diff["new"]]),
                        width="stretch", hide_index=True,
                    )
                else:
                    st.caption("無")
            with _snap_cols[1]:
                st.markdown("**🔁 連續入選**")
                if _diff["continuing"]:
                    st.dataframe(
                        pd.DataFrame([{
                            "代號": r["code"], "名稱": r["name"],
                            "連續次數": r["streak"], "起漲分數": r["score"],
                            "分數變化": r["score_delta"],
                            "突破確認": ("🚀 盤中突破（即時）"
                                         if r.get("intraday_breakout")
                                         else "🚀 收盤確認" if r.get("breakout")
                                         else ""),
                        } for r in _diff["continuing"]]),
                        width="stretch", hide_index=True,
                    )
                else:
                    st.caption("無")
            with _snap_cols[2]:
                st.markdown("**📉 掉出榜**")
                if _diff["dropped"]:
                    st.dataframe(
                        pd.DataFrame([{
                            "代號": r["code"], "名稱": r["name"],
                            "上次分數": r["score"], "上次區間位置%": r["pos"],
                            "突破確認": "🚀 收盤確認" if r.get("breakout") else "",
                        } for r in _diff["dropped"]]),
                        width="stretch", hide_index=True,
                    )
                else:
                    st.caption("無")

        # ---------- 掉出榜但接近突破追蹤 ----------
        # 轉強掉出榜（例：位階升破上限）但接近前 60 日高點者，
        # 盤中突破時低基期結果表看不到，另列追蹤區即時標示。
        st.markdown("### 👀 掉出榜但接近突破追蹤")
        st.caption(
            "曾入選同條件快照、目前掉出榜，但距前 60 日高點 5% 內"
            "（含已突破）的股票；盤中即時價站上高點即標「🚀 盤中突破（即時）」，"
            "不等收盤。曾接近突破後拉回、距高點未跌破 10% 者仍追蹤；"
            "距高點跌破 10%、掉出超過 20 個交易日或重新入選即離開追蹤區。"
            "與上方篩選同一次掃描資料計算，不改篩選條件。"
        )
        if "距前60日高點%" not in metrics_df.columns:
            st.info("目前是舊版掃描快取，沒有前 60 日高點距離資料，"
                    "請再按一次「🚀 開始篩選」。")
        else:
            _div_codes = (
                {str(c) for c, d in _div_info.items()
                 if d.get("has_dividend")}
                if scr_dividend_only and _div_ok else None
            )
            _risk_codes = _risk if scr_exclude_risk and _risk_ok else None
            _tracking = dropped_near_breakout(
                _history, _current_snap, metrics_df, _thresholds,
                dividend_codes=_div_codes, risk_codes=_risk_codes,
            )
            if _tracking.empty:
                st.caption("目前沒有掉出榜但接近突破的股票。")
            else:
                _tracking_cols = [
                    "代號", "名稱", "現價", "前60日高點", "距前60日高點%",
                    "起漲分數", "五線譜位階", "偏離TL%", "掉出原因",
                    "最後入選", "突破標記",
                ]
                st.dataframe(
                    _tracking[_tracking_cols],
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "距前60日高點%": st.column_config.NumberColumn(
                            format="%+.1f%%"),
                        "偏離TL%": st.column_config.NumberColumn(
                            format="%+.1f%%"),
                    },
                )
                _render_pick_buttons(
                    _tracking, "dropped_tracking",
                    card_source_df=metrics_df, option_labels=
                    [f"{r['代號']} {r['名稱']}（距前60日高點 "
                     f"{r['距前60日高點%']:+.1f}%）"
                     for _, r in _tracking.iterrows()],
                )

        # ---------- 起漲分數回測 ----------
        st.markdown("### 📊 起漲分數回測：分數高真的比較會漲嗎？")
        st.caption(
            "用目前的篩選門檻，回到過去約一年內每 30 個交易日共 9 個時間點，"
            "只用當時以前的資料重新篩選與評分（不偷看未來），"
            "再看通過門檻的股票之後 60 個交易日的實際報酬，依分數分組比較。"
            "全市場第一次執行約需數分鐘，結果快取 24 小時。"
        )
        if st.button("▶️ 執行回測（用目前門檻與上次掃描範圍）"):
            bt_tuples = st.session_state.get("screener_stock_tuples")
            if not bt_tuples:
                st.warning("請先按一次「🚀 開始篩選」，回測會用同一個掃描範圍。")
            else:
                thresholds_tuple = (
                    scr_max_pos, scr_max_amp, scr_max_vol, scr_min_avg_vol,
                    scr_exclude_financial, scr_exclude_breakdown,
                )
                bt_bar = st.progress(0, text=f"回測中…共 {len(bt_tuples)} 檔")
                bt_dfs = []
                try:
                    for start in range(0, len(bt_tuples), 200):
                        chunk = bt_tuples[start : start + 200]
                        chunk_df, _ = _cached_backtest_chunk(
                            chunk, used_years,
                            st.session_state.get("screener_adjusted", False),
                            thresholds_tuple,
                        )
                        if not chunk_df.empty:
                            bt_dfs.append(chunk_df)
                        done = min(start + 200, len(bt_tuples))
                        bt_bar.progress(done / len(bt_tuples),
                                        text=f"回測中…{done}/{len(bt_tuples)} 檔")
                    st.session_state.backtest_detail = (
                        pd.concat(bt_dfs, ignore_index=True)
                        if bt_dfs else pd.DataFrame()
                    )
                    st.session_state.backtest_label = (
                        f"{scr_preset}｜N = {used_years} 年｜"
                        f"位置 ≤{scr_max_pos}%、振幅 ≤{scr_max_amp}%、"
                        f"波動 ≤{scr_max_vol}%、均量 ≥{scr_min_avg_vol} 張"
                    )
                except Exception as e:
                    st.error(f"回測失敗：{e}")
                bt_bar.empty()

        if "backtest_detail" in st.session_state:
            bt_detail = st.session_state.backtest_detail
            st.caption(f"回測條件：{st.session_state.get('backtest_label', '')}")
            if bt_detail.empty:
                st.info("過去九個時間點都沒有股票通過目前門檻，沒有樣本可回測；"
                        "可放寬門檻（切到自訂）再執行。")
            else:
                bt_summary = summarize_backtest(bt_detail)
                st.dataframe(
                    bt_summary,
                    width="stretch",
                    hide_index=True,
                    column_config={
                        "平均60日報酬%": st.column_config.NumberColumn(format="%.1f%%"),
                        "中位數60日報酬%": st.column_config.NumberColumn(format="%.1f%%"),
                        "上漲比例%": st.column_config.NumberColumn(format="%.0f%%"),
                        "漲幅≥10%比例%": st.column_config.NumberColumn(format="%.0f%%"),
                    },
                )
                st.caption(
                    f"共 {len(bt_detail)} 個樣本（同一檔在不同時間點會重複計入，"
                    "時間點彼此重疊）；股票清單為目前上市櫃名單，已下市股票不在內，"
                    "報酬未計交易成本與股利。樣本少時結論不穩定。"
                )
                with st.expander("看回測明細（依報酬排序）"):
                    st.dataframe(
                        bt_detail.sort_values("之後60日報酬%", ascending=False),
                        width="stretch",
                        hide_index=True,
                    )
                    st.download_button(
                        "⬇️ 下載回測明細 CSV",
                        data=bt_detail.to_csv(index=False).encode("utf-8-sig"),
                        file_name=f"score_backtest_N{used_years}y.csv",
                        mime="text/csv",
                    )

# ==================================================
# 四、強勢突破掃描 + 產業輪動（全市場，與低基期互補）
# ==================================================
st.divider()
st.markdown("## 🔥 強勢突破掃描")
st.caption(
    "全市場找剛突破前 60 日高點、量能放大、站上季線與年線的強勢股，"
    "與低基期篩選互補（一個追強、一個找便宜）。強度分數為突破幅度、"
    "量比與均線的透明加權，只當排序參考。首次全市場掃描約需數分鐘，"
    "結果快取 6 小時；調整門檻不用重新掃描。"
)


mom_col1, mom_col2, mom_col3 = st.columns(3)
with mom_col1:
    mom_min_breakout = st.slider(
        "突破幅度下限 %（0 = 已突破前60日高點）", -5.0, 5.0, 0.0, 0.5,
        key="mom_min_breakout",
        help="負值代表接近高點也算，例如 -2 表示距前60日高點 2% 以內",
    )
    mom_min_vol_ratio = st.slider(
        "量比 20/60 下限", 0.5, 3.0, 1.2, 0.1, key="mom_min_vol_ratio")
with mom_col2:
    mom_min_avg_vol = st.slider(
        "最低 20 日均量（張）", 0, 5000, 500, 50, key="mom_min_avg_vol")
with mom_col3:
    mom_require_ma60 = st.toggle("需站上季線", value=True, key="mom_require_ma60")
    mom_require_ma240 = st.toggle("需站上年線", value=True, key="mom_require_ma240")
    mom_intraday = st.toggle(
        "⚡ 盤中即時價掃描", value=True, key="mom_intraday",
        help="盤中（09:00–13:30）以即時市價（鉅亨 cnyes 為主、證交所 MIS 補漏）"
             "重算突破幅度/量比/強度，現價站上前60日高點即標記"
             "「🚀 盤中突破（即時）」，不等收盤；成交量為實際量，量比以累計量估算全日量；"
             "非盤中自動退回收盤。產業輪動同步使用盤中結果",
    )

if st.button("🔥 開始強勢突破掃描", type="primary", key="mom_scan_btn"):
    with st.spinner("取得上市櫃股票清單中…"):
        _mom_stock_list, _mom_universe_status = _get_stock_list()
    if not _mom_stock_list:
        st.error("無法取得股票清單（證交所/櫃買中心 OpenAPI 連線失敗），請稍後再試。")
    elif not _mom_universe_status["complete"]:
        st.warning(f"⚠️ {_mom_universe_status['message']}；"
                   "清單來源暫時異常，請稍後重新掃描。")
    else:
        _mom_tuples = tuple(
            (s["code"], s["name"], s["ticker"], s["market"], s["industry"])
            for s in _mom_stock_list
        )
        _mom_quotes, _mom_intraday_info = _intraday_decision(
            _mom_tuples, mom_intraday)
        _mom_bar = st.progress(
            0, text=f"掃描中…共 {len(_mom_tuples)} 檔（首次全市場約需數分鐘）")
        _mom_dfs = []
        _mom_stats = {"total": len(_mom_tuples), "ok": 0, "failed": 0,
                      "intraday_applied": 0}
        try:
            for _start in range(0, len(_mom_tuples), 200):
                _chunk = _mom_tuples[_start : _start + 200]
                # 與低基期 N=3 共用同一份歷史快取，不重複下載
                _histories = _cached_history_chunk(_chunk, 3, False)
                _chunk_list = [
                    {"code": c, "name": n, "ticker": tk, "market": m,
                     "industry": i}
                    for c, n, tk, m, i in _chunk
                ]
                _chunk_df, _chunk_stats = (
                    momentum_metrics_from_histories(
                        _chunk_list, _histories, intraday_quotes=_mom_quotes))
                if not _chunk_df.empty:
                    _mom_dfs.append(_chunk_df)
                _mom_stats["ok"] += _chunk_stats["ok"]
                _mom_stats["failed"] += _chunk_stats["failed"]
                _mom_stats["intraday_applied"] += _chunk_stats["intraday_applied"]
                _done = min(_start + 200, len(_mom_tuples))
                _mom_bar.progress(
                    _done / len(_mom_tuples),
                    text=f"掃描中…{_done}/{len(_mom_tuples)} 檔")
            st.session_state.momentum_metrics = (
                pd.concat(_mom_dfs, ignore_index=True) if _mom_dfs else pd.DataFrame()
            )
            st.session_state.momentum_stats = _mom_stats
            st.session_state.momentum_universe_status = _mom_universe_status
            if (_mom_intraday_info["applied"]
                    and _mom_stats["intraday_applied"] == 0):
                _mom_intraday_info = {
                    **_mom_intraday_info, "applied": False,
                    "message": "盤中即時價未能套用，本次以收盤價掃描。"}
            st.session_state.momentum_intraday = _mom_intraday_info
        except Exception as e:
            st.error(f"強勢突破掃描失敗：{e}")
        _mom_bar.empty()

_mom_strong = None
if "momentum_metrics" in st.session_state:
    _mom_metrics = st.session_state.momentum_metrics
    _mom_stats = st.session_state.get("momentum_stats", {})
    if _mom_metrics.empty:
        st.warning("本次掃描沒有取得任何股票資料（可能被 Yahoo 限流），請稍後再試。")
    else:
        _mom_date = _mom_metrics["資料日期"].max()
        st.caption(
            f"全市場掃描｜涵蓋 {_mom_stats.get('total', 0)} 檔，"
            f"成功 {_mom_stats.get('ok', 0)} 檔，失敗/資料不足 "
            f"{_mom_stats.get('failed', 0)} 檔｜資料日期：{_mom_date}"
        )
        _mom_universe = st.session_state.get("momentum_universe_status") or {}
        if _mom_universe and not _mom_universe.get("complete"):
            st.warning(f"⚠️ {_mom_universe.get('message', '清單不完整')}；"
                       "清單來源暫時異常，請稍後重新掃描。")
        _mom_intraday = st.session_state.get("momentum_intraday") or {}
        if _mom_intraday.get("applied"):
            st.caption(
                f"⚡ 盤中即時價掃描｜報價時間 {_mom_intraday.get('trade_date')} "
                f"{_mom_intraday.get('quote_time')}（{_mom_intraday.get('source') or '即時價'}，"
                f"套用 {_mom_stats.get('intraday_applied', 0)} 檔）；"
                "🚀 盤中突破（即時）為現價站上前60日高點的即時訊號，"
                "與收盤確認分開標示；成交量為實際量，量比以累計量估算全日量，僅供參考。"
            )
        elif _mom_intraday.get("message"):
            st.caption(_mom_intraday["message"])
        _mom_strong = filter_momentum(
            _mom_metrics,
            min_breakout=mom_min_breakout,
            min_vol_ratio=mom_min_vol_ratio,
            min_avg_vol=mom_min_avg_vol,
            require_ma60=mom_require_ma60,
            require_ma240=mom_require_ma240,
        )
        st.markdown(f"### 強勢突破結果：{len(_mom_strong)} 檔")
        if _mom_strong.empty:
            st.info("沒有符合條件的強勢股，可放寬突破幅度或量比門檻再看（不用重新掃描）。")
        else:
            _mom_cols = [
                "代號", "名稱", "產業", "現價", "突破幅度%", "距一年高點%",
                "量比20/60", "20日均量(張)", "強度分數", "五線譜位階", "觸發訊號",
            ]
            st.dataframe(
                _mom_strong[_mom_cols],
                width="stretch",
                hide_index=True,
                column_config={
                    "強度分數": st.column_config.ProgressColumn(
                        "強度分數", min_value=0, max_value=100, format="%d"),
                    "突破幅度%": st.column_config.NumberColumn(format="%+.1f%%"),
                    "距一年高點%": st.column_config.NumberColumn(format="%.1f%%"),
                },
            )
            st.download_button(
                "⬇️ 下載強勢突破結果 CSV",
                data=_mom_strong[_mom_cols + ["ticker", "資料日期"]]
                .to_csv(index=False).encode("utf-8-sig"),
                file_name=f"momentum_breakout_{_mom_date}.csv",
                mime="text/csv",
                key="mom_csv_btn",
            )
            _mom_options = [
                f"{row['代號']} {row['名稱']}（強度 {row['強度分數']}）"
                for _, row in _mom_strong.iterrows()
            ]
            _render_pick_buttons(
                _mom_strong.reset_index(drop=True), "mom", _mom_options)

# ---------- 產業輪動（共用上方全市場掃描資料） ----------
st.divider()
st.markdown("## 🔄 產業輪動")
st.caption(
    "依產業彙總近 20/60 日報酬中位數、上漲家數比例與強勢股檔數，"
    "看資金正在流向哪個產業。資料來自上方強勢突破掃描（同一份全市場行情），"
    "先按一次「開始強勢突破掃描」才有資料。"
)

if "momentum_metrics" in st.session_state and not st.session_state.momentum_metrics.empty:
    _rotation = industry_rotation(
        st.session_state.momentum_metrics, _mom_strong)
    st.dataframe(
        _rotation,
        width="stretch",
        hide_index=True,
        column_config={
            "近20日報酬中位數%": st.column_config.NumberColumn(format="%+.1f%%"),
            "近60日報酬中位數%": st.column_config.NumberColumn(format="%+.1f%%"),
            "上漲家數比例%": st.column_config.NumberColumn(format="%.0f%%"),
        },
    )
    _rot_industry = st.selectbox(
        "選擇產業看強勢股",
        options=list(_rotation["產業"]),
        key="rotation_industry",
    )
    _rot_strong = (
        _mom_strong[_mom_strong["產業"] == _rot_industry]
        if _mom_strong is not None and not _mom_strong.empty
        else pd.DataFrame()
    )
    if not _rot_strong.empty:
        st.markdown(f"**{_rot_industry} 強勢股（{len(_rot_strong)} 檔）**")
        st.dataframe(
            _rot_strong[["代號", "名稱", "現價", "突破幅度%", "量比20/60",
                         "強度分數", "五線譜位階", "觸發訊號"]],
            width="stretch",
            hide_index=True,
        )
        _render_pick_buttons(
            _rot_strong.reset_index(drop=True),
            f"rotation_strong_{_rot_industry}",
            [
                f"{row['代號']} {row['名稱']}（強度 {row['強度分數']}）"
                for _, row in _rot_strong.iterrows()
            ],
        )
    else:
        st.info(f"{_rot_industry} 目前沒有符合上方門檻的強勢股；"
                "以下為該產業近60日報酬前 10 名。")
        _rot_top = (
            st.session_state.momentum_metrics[
                st.session_state.momentum_metrics["產業"] == _rot_industry
            ]
            .sort_values("近60日報酬%", ascending=False)
            .head(10)
        )
        st.dataframe(
            _rot_top[["代號", "名稱", "現價", "近20日報酬%", "近60日報酬%",
                      "量比20/60", "五線譜位階"]],
            width="stretch",
            hide_index=True,
        )
        _render_pick_buttons(
            _rot_top.reset_index(drop=True),
            f"rotation_top_{_rot_industry}",
            [
                f"{row['代號']} {row['名稱']}"
                f"（近60日報酬 {row['近60日報酬%']:+.1f}%）"
                for _, row in _rot_top.iterrows()
            ],
        )
    if "偏離TL%" not in st.session_state.momentum_metrics.columns:
        st.info("重新按「🔥 開始強勢突破掃描」後顯示位階低檔未啟動清單。")
    else:
        _rot_low = industry_low_level(
            st.session_state.momentum_metrics, _rot_industry, _mom_strong)
        if len(_rot_low) > 15:
            st.markdown(
                f"**{_rot_industry} 位階低檔未啟動（共 {len(_rot_low)} 檔，"
                "列最便宜 15 檔）**")
        else:
            st.markdown(f"**{_rot_industry} 位階低檔未啟動（{len(_rot_low)} 檔）**")
        if not _rot_low.empty:
            st.dataframe(
                _rot_low.head(15)[["代號", "名稱", "現價", "突破幅度%",
                                   "量比20/60", "五線譜位階", "偏離TL%",
                                   "距一年高點%"]],
                width="stretch",
                hide_index=True,
                column_config={
                    "突破幅度%": st.column_config.NumberColumn(format="%+.1f%%"),
                    "偏離TL%": st.column_config.NumberColumn(format="%+.1f%%"),
                    "距一年高點%": st.column_config.NumberColumn(format="%.1f%%"),
                },
            )
            _rot_low_shown = _rot_low.head(15).reset_index(drop=True)
            _render_pick_buttons(
                _rot_low_shown,
                f"rotation_low_{_rot_industry}",
                [
                    f"{row['代號']} {row['名稱']}"
                    f"（偏離TL {row['偏離TL%']:+.1f}%）"
                    for _, row in _rot_low_shown.iterrows()
                ],
            )
else:
    st.info("尚未掃描，請先按上方「🔥 開始強勢突破掃描」。")



# ---------- 月K低檔長期盤整、尚未突破候選 ----------
st.divider()
st.markdown("## 🌙 月K低檔盤整候選")
st.caption(
    "找月K早期高點大跌後、低檔盤整多年、月均線糾結走平，"
    "目前接近盤整上緣但還沒出現起漲長紅K的候選股：短月均線上彎、"
    "量能溫和放大、月K收紅為預兆。已大幅突破上緣者排除（那是強勢突破掃描）。"
    "盤整區間不含當月；低檔比值 = 盤整上緣 ÷ 盤整前高點，越低跌得越深。"
    "首次全市場掃描需下載多年歷史、約需數分鐘，結果快取 6 小時；調整門檻不用重新掃描。"
)

MB_PRESETS = {
    "保守長盤整": {
        "desc": "盤整 5 年、振幅 60、低檔比值 0.65、距上緣 -10%～+2%、月量比 1.2、糾結 10%，清單少但線型最乾淨",
        "base_years": 5, "max_amp": 60, "max_low": 0.65,
        "dist_min": -10, "dist_max": 2, "min_vol": 1.2, "max_spread": 10,
        "min_avg_vol": 500, "exclude_fin": True,
        "include_started": False, "require_ma_turn": True,
    },
    "平衡": {
        "desc": "盤整 3 年、振幅 80、低檔比值 0.75、距上緣 -10%～+2%、月量比 1.2、糾結 15%（回測預設）",
        "base_years": 3, "max_amp": 80, "max_low": 0.75,
        "dist_min": -10, "dist_max": 2, "min_vol": 1.2, "max_spread": 15,
        "min_avg_vol": 500, "exclude_fin": True,
        "include_started": False, "require_ma_turn": True,
    },
    "接近突破": {
        "desc": "盤整 3 年、距上緣 -5%～+2%、月量比 1.5，只看已貼近上緣且量能明顯放大者",
        "base_years": 3, "max_amp": 80, "max_low": 0.75,
        "dist_min": -5, "dist_max": 2, "min_vol": 1.5, "max_spread": 15,
        "min_avg_vol": 500, "exclude_fin": True,
        "include_started": False, "require_ma_turn": True,
    },
    "已起漲追蹤": {
        "desc": "包含已起漲開、振幅 100、低檔比值 0.85、月量比 0.8，看已突破盤整上緣者（標示「🚀 已突破」）",
        "base_years": 3, "max_amp": 100, "max_low": 0.85,
        "dist_min": -30, "dist_max": 10, "min_vol": 0.8, "max_spread": 25,
        "min_avg_vol": 100, "exclude_fin": True,
        "include_started": True, "require_ma_turn": True,
    },
}
MB_WIDGET_KEYS = {
    "base_years": "mb_base_years", "max_amp": "mb_max_amp",
    "max_low": "mb_max_low", "dist_min": "mb_dist_min",
    "dist_max": "mb_dist_max", "min_vol": "mb_min_vol",
    "max_spread": "mb_max_spread", "min_avg_vol": "mb_min_avg_vol",
    "exclude_fin": "mb_exclude_fin",
    "include_started": "mb_include_started",
    "require_ma_turn": "mb_require_ma_turn",
}


def _apply_mb_preset():
    preset = MB_PRESETS.get(st.session_state.get("mb_preset"))
    if preset:  # 自訂：保留目前數值，自由細調
        for field, key in MB_WIDGET_KEYS.items():
            st.session_state[key] = preset[field]


for _field, _key in MB_WIDGET_KEYS.items():
    st.session_state.setdefault(_key, MB_PRESETS["平衡"][_field])

mb_preset = st.radio(
    "篩選目的",
    list(MB_PRESETS) + ["自訂"],
    index=1,
    horizontal=True,
    key="mb_preset",
    on_change=_apply_mb_preset,
    help="選預設模式會自動套用建議門檻（含盤整年數）；選「自訂」可自由細調下方所有設定（從目前數值開始）。切換門檻即時套用不用重新掃描，盤整年數變更才需重新掃描",
)
mb_is_custom = mb_preset == "自訂"
if mb_is_custom:
    st.caption("自訂模式：下方門檻可自由調整。")
else:
    st.caption(f"{mb_preset}：{MB_PRESETS[mb_preset]['desc']}。想微調請切換到「自訂」。")

mb_col1, mb_col2, mb_col3 = st.columns(3)
with mb_col1:
    mb_base_years = st.selectbox(
        "盤整年數（月K）", options=[3, 5], key="mb_base_years",
        disabled=not mb_is_custom,
        help="盤整區間長度（不含當月）；改年數需重新掃描")
    mb_max_amp = st.slider(
        "盤整振幅上限 %（月收盤高低）", 30, 150, step=5, key="mb_max_amp",
        disabled=not mb_is_custom)
    mb_max_low = st.slider(
        "低檔比值上限（上緣÷盤整前高點）", 0.4, 1.0, step=0.05,
        key="mb_max_low", disabled=not mb_is_custom,
        help="0.75 表示盤整上緣只有早期高點的 75%，越小代表低檔盤整越明確")
with mb_col2:
    mb_dist_min = st.slider(
        "距盤整上緣下限 %（接近程度）", -30, 0, step=1, key="mb_dist_min",
        disabled=not mb_is_custom,
        help="-10 表示現價在上緣下方 10% 以內才算接近起漲（回測較佳）")
    mb_dist_max = st.slider(
        "距盤整上緣上限 %（已突破排除）", 0, 10, step=1, key="mb_dist_max",
        disabled=not mb_is_custom,
        help="2 表示剛碰/微幅突破上緣 2% 以內還算候選，超過視為已起漲排除")
    mb_min_vol = st.slider(
        "月量比下限（當月估算量÷前12月均量）", 0.5, 2.5, step=0.1,
        key="mb_min_vol", disabled=not mb_is_custom)
with mb_col3:
    mb_max_spread = st.slider(
        "月均線糾結度上限 %", 5, 40, step=1, key="mb_max_spread",
        disabled=not mb_is_custom,
        help="上個月 6/12/24 月均線間距÷股價，越小越糾結走平")
    mb_min_avg_vol = st.slider(
        "最低 20 日均量（張）", 0, 5000, step=50, key="mb_min_avg_vol",
        disabled=not mb_is_custom)
    mb_exclude_fin = st.toggle(
        "排除金融股", key="mb_exclude_fin", disabled=not mb_is_custom)
    mb_include_started = st.toggle(
        "包含已起漲（已突破盤整上緣）",
        key="mb_include_started", disabled=not mb_is_custom,
        help="預設關：只看尚未突破的起漲前候選（距上緣上限滑桿、"
             "當月漲幅 >20% 排除）。開啟後同時放寬這兩個上限，"
             "已突破者在結果標示「🚀 已突破 +x%」並排在候選之後")
    mb_require_ma_turn = st.toggle(
        "需月均線轉強", key="mb_require_ma_turn", disabled=not mb_is_custom,
        help="短月均線上彎且站上長均線才入選（原硬性條件，現可關閉）")
    mb_intraday = st.toggle(
        "⚡ 盤中即時價掃描", value=True, key="mb_intraday",
        help="盤中（09:00–13:30）以即時市價（鉅亨 cnyes 為主、證交所 MIS 補漏）"
             "作為當月月K現價重算距上緣/評分；月量以累計量估算，量比僅供參考；"
             "非盤中自動退回收盤")

if st.button("🌙 開始月K盤整候選掃描", type="primary", key="mb_scan_btn"):
    with st.spinner("取得上市櫃股票清單中…"):
        _mb_stock_list, _mb_universe_status = _get_stock_list()
    if not _mb_stock_list:
        st.error("無法取得股票清單（證交所/櫃買中心 OpenAPI 連線失敗），請稍後再試。")
    elif not _mb_universe_status["complete"]:
        st.warning(f"⚠️ {_mb_universe_status['message']}；"
                   "清單來源暫時異常，請稍後重新掃描。")
    else:
        _mb_tuples = tuple(
            (s["code"], s["name"], s["ticker"], s["market"], s["industry"])
            for s in _mb_stock_list
        )
        _mb_quotes, _mb_intraday_info = _intraday_decision(
            _mb_tuples, mb_intraday)
        _mb_hist_years = int(mb_base_years) + 5
        _mb_bar = st.progress(
            0, text=f"掃描中…共 {len(_mb_tuples)} 檔（首次約需數分鐘）")
        _mb_dfs = []
        _mb_stats = {"total": len(_mb_tuples), "ok": 0, "failed": 0,
                     "intraday_applied": 0}
        try:
            for _start in range(0, len(_mb_tuples), 200):
                _chunk = _mb_tuples[_start : _start + 200]
                _histories = _cached_history_chunk(
                    _chunk, _mb_hist_years, False)
                _chunk_list = [
                    {"code": c, "name": n, "ticker": tk, "market": m,
                     "industry": i}
                    for c, n, tk, m, i in _chunk
                ]
                _chunk_df, _chunk_stats = (
                    monthly_base_metrics_from_histories(
                        _chunk_list, _histories,
                        base_months=int(mb_base_years) * 12,
                        intraday_quotes=_mb_quotes))
                if not _chunk_df.empty:
                    _mb_dfs.append(_chunk_df)
                _mb_stats["ok"] += _chunk_stats["ok"]
                _mb_stats["failed"] += _chunk_stats["failed"]
                _mb_stats["intraday_applied"] += _chunk_stats["intraday_applied"]
                _done = min(_start + 200, len(_mb_tuples))
                _mb_bar.progress(
                    _done / len(_mb_tuples),
                    text=f"掃描中…{_done}/{len(_mb_tuples)} 檔")
            st.session_state.monthly_base_metrics = (
                pd.concat(_mb_dfs, ignore_index=True) if _mb_dfs
                else pd.DataFrame()
            )
            st.session_state.monthly_base_stats = _mb_stats
            st.session_state.monthly_base_universe_status = _mb_universe_status
            st.session_state.monthly_base_years = int(mb_base_years)
            if (_mb_intraday_info["applied"]
                    and _mb_stats["intraday_applied"] == 0):
                _mb_intraday_info = {
                    **_mb_intraday_info, "applied": False,
                    "message": "盤中即時價未能套用，本次以收盤價掃描。"}
            st.session_state.monthly_base_intraday = _mb_intraday_info
        except Exception as e:
            st.error(f"月K盤整候選掃描失敗：{e}")
        _mb_bar.empty()

if "monthly_base_metrics" in st.session_state:
    _mb_metrics = st.session_state.monthly_base_metrics
    _mb_stats = st.session_state.get("monthly_base_stats", {})
    if _mb_metrics.empty:
        st.warning("本次掃描沒有取得任何股票資料（可能被 Yahoo 限流），請稍後再試。")
    else:
        _mb_date = _mb_metrics["資料日期"].max()
        st.caption(
            f"全市場掃描｜盤整 {st.session_state.get('monthly_base_years', 3)} 年"
            f"｜涵蓋 {_mb_stats.get('total', 0)} 檔，"
            f"成功 {_mb_stats.get('ok', 0)} 檔，失敗/資料不足 "
            f"{_mb_stats.get('failed', 0)} 檔｜資料日期：{_mb_date}"
        )
        _mb_intraday_info = st.session_state.get("monthly_base_intraday") or {}
        if _mb_intraday_info.get("applied"):
            st.caption(
                f"⚡ 盤中即時價掃描｜報價時間 {_mb_intraday_info.get('trade_date')} "
                f"{_mb_intraday_info.get('quote_time')}（{_mb_intraday_info.get('source') or '即時價'}，"
                f"套用 {_mb_stats.get('intraday_applied', 0)} 檔）；"
                "當月月K以即時價計算，月量為累計量估算，量比僅供參考。"
            )
        elif _mb_intraday_info.get("message"):
            st.caption(_mb_intraday_info["message"])
        if st.session_state.get("monthly_base_years") != int(mb_base_years):
            st.info("盤整年數已變更，請重新按「🌙 開始月K盤整候選掃描」。")
        _mb_result = filter_monthly_base(
            _mb_metrics,
            max_amp=float(mb_max_amp),
            max_low_ratio=float(mb_max_low),
            dist_min=float(mb_dist_min),
            dist_max=(999.0 if mb_include_started
                      else float(mb_dist_max)),
            min_vol_ratio=float(mb_min_vol),
            max_spread=float(mb_max_spread),
            min_avg_vol=int(mb_min_avg_vol),
            exclude_financial=bool(mb_exclude_fin),
            require_ma_turn=bool(mb_require_ma_turn),
            max_month_gain=(999.0 if mb_include_started else 20.0),
        )
        st.markdown(f"### 月K盤整候選結果：{len(_mb_result)} 檔")
        if _mb_result.empty:
            st.info("沒有符合條件的候選股，可放寬振幅/低檔比值/接近程度門檻再看（不用重新掃描）。")
        else:
            _mb_cols = [
                "代號", "名稱", "產業", "現價", "突破狀態", "盤整區間", "盤整振幅%",
                "低檔比值", "距盤整上緣%", "當月漲幅%", "月量比",
                "均線糾結度%", "預兆評分", "五線譜位階", "觸發訊號",
            ]
            st.dataframe(
                _mb_result[_mb_cols],
                width="stretch",
                hide_index=True,
                column_config={
                    "預兆評分": st.column_config.ProgressColumn(
                        "預兆評分", min_value=0, max_value=100, format="%d"),
                    "距盤整上緣%": st.column_config.NumberColumn(format="%+.1f%%"),
                    "當月漲幅%": st.column_config.NumberColumn(format="%+.1f%%"),
                    "盤整振幅%": st.column_config.NumberColumn(format="%.0f%%"),
                    "均線糾結度%": st.column_config.NumberColumn(format="%.0f%%"),
                },
            )
            st.download_button(
                "⬇️ 下載月K盤整候選結果 CSV",
                data=_mb_result[_mb_cols + ["ticker", "資料日期"]]
                .to_csv(index=False).encode("utf-8-sig"),
                file_name=f"monthly_base_candidates_{_mb_date}.csv",
                mime="text/csv",
                key="mb_csv_btn",
            )
            _render_pick_buttons(
                _mb_result.reset_index(drop=True),
                "monthly_base",
                [
                    f"{row['代號']} {row['名稱']}（預兆評分 {row['預兆評分']}）"
                    for _, row in _mb_result.iterrows()
                ],
            )



# ==================================================
# 📉 跌深反彈候選（v1.17.2 同步）
# 上升趨勢股突然跌深：日K五線譜（3.5 年）斜率為正、位階掉到
# TL-1SD 以下、近120日大幅回檔、目前仍未漲回。
# 與低基期盤整篩選不同：低基期找長期低檔盤整的便宜股，
# 本區塊找趨勢向上但短線急跌的股票。與強勢突破/低基期 N=3
# 共用歷史快取（3 年下載含緩衝），不寫每日快照。
# ==================================================
st.divider()
st.markdown("## 📉 跌深反彈候選")
st.caption(
    "找五線譜斜率為正（上升趨勢）、卻突然跌深的股票：日K五線譜以 3.5 年計算，"
    "位階 z =（現價 - TL）÷ 標準差，z ≤ -1 表示已跌到 TL-1SD 以下；"
    "近120日最大回檔看跌深低點相對其前高點跌了多少，距低點反彈看已從坑底回來多少。"
    "與低基期盤整篩選不同（那邊找長期低檔盤整的便宜股）。"
    "上市未滿約 2 年（500 個交易日）資料不足者不列入；"
    "開啟「近120日曾跌破 TL-2SD」時，歷史不足 1,001 個交易日（約 4 年）、"
    "無法算完整近120日最低z且現價未在 TL-2SD 以下者不列入"
    "（現位階z ≤ -2 者視為曾跌破、照常列入）。未還原股價計算，"
    "與主畫面預設一致。調整門檻不用重新掃描。"
)

OS_PRESETS = {
    "平衡": {
        "desc": "斜率年化 ≥0%、位階 z ≤ -1.25（TL-1SD 以下再深一點）、近120日回檔 ≥30%、近120日曾跌破 TL-2SD、有配息、排除利空與金融股（回測預設）",
        "min_slope": 0, "max_z": -1.25, "min_dd": 30,
        "rebound_min": 0, "rebound_max": 100,
        "min_avg_vol": 500, "min_yield": 0.0,
        "exclude_fin": True, "dividend_only": True, "exclude_risk": True,
        "below_2sd": True,
    },
    "跌深中（坑底）": {
        "desc": "位階 z ≤ -2（TL-2SD 以下）、回檔 ≥30%、距低點反彈 ≤10%，還在坑底附近、尚未反彈",
        "min_slope": 0, "max_z": -2.0, "min_dd": 30,
        "rebound_min": 0, "rebound_max": 10,
        "min_avg_vol": 500, "min_yield": 0.0,
        "exclude_fin": True, "dividend_only": True, "exclude_risk": True,
        "below_2sd": True,
    },
    "開始反彈": {
        "desc": "位階 z ≤ -1.25、回檔 ≥30%、近120日曾跌破 TL-2SD、已自低點反彈 ≥10% 但仍在 TL-1SD 以下（如神達現況）",
        "min_slope": 0, "max_z": -1.25, "min_dd": 30,
        "rebound_min": 10, "rebound_max": 100,
        "min_avg_vol": 500, "min_yield": 0.0,
        "exclude_fin": True, "dividend_only": True, "exclude_risk": True,
        "below_2sd": True,
    },
    "保守": {
        "desc": "斜率年化 ≥10%、位階 z ≤ -1.25、回檔 ≥30%、近120日曾跌破 TL-2SD、反彈 5–50%、殖利率 ≥3%、均量 ≥1000 張",
        "min_slope": 10, "max_z": -1.25, "min_dd": 30,
        "rebound_min": 5, "rebound_max": 50,
        "min_avg_vol": 1000, "min_yield": 3.0,
        "exclude_fin": True, "dividend_only": True, "exclude_risk": True,
        "below_2sd": True,
    },
}
OS_WIDGET_KEYS = {
    "min_slope": "os_min_slope", "max_z": "os_max_z", "min_dd": "os_min_dd",
    "rebound_min": "os_rebound_min", "rebound_max": "os_rebound_max",
    "min_avg_vol": "os_min_avg_vol", "min_yield": "os_min_yield",
    "exclude_fin": "os_exclude_fin", "dividend_only": "os_dividend_only",
    "exclude_risk": "os_exclude_risk", "below_2sd": "os_below_2sd",
}


def _apply_os_preset():
    preset = OS_PRESETS.get(st.session_state.get("os_preset"))
    if preset:  # 自訂：保留目前數值，自由細調
        for field, key in OS_WIDGET_KEYS.items():
            st.session_state[key] = preset[field]


for _field, _key in OS_WIDGET_KEYS.items():
    st.session_state.setdefault(_key, OS_PRESETS["平衡"][_field])

os_preset = st.radio(
    "篩選目的",
    list(OS_PRESETS) + ["自訂"],
    index=0,
    horizontal=True,
    key="os_preset",
    on_change=_apply_os_preset,
    help="選預設模式會自動套用建議門檻；選「自訂」可自由細調下方所有設定"
         "（從目前數值開始）。切換門檻即時套用不用重新掃描",
)
os_is_custom = os_preset == "自訂"
if os_is_custom:
    st.caption("自訂模式：下方門檻可自由調整。")
else:
    st.caption(f"{os_preset}：{OS_PRESETS[os_preset]['desc']}。想微調請切換到「自訂」。")

os_col1, os_col2, os_col3 = st.columns(3)
with os_col1:
    os_scope = st.radio(
        "篩選範圍",
        ["全市場（上市櫃普通股）", "僅追蹤清單"],
        horizontal=False,
        key="os_scope",
        help="僅追蹤清單只含台股上市櫃標的（.TW/.TWO），指數/美股不列入",
    )
    os_min_slope = st.slider(
        "五線譜斜率年化下限 %", -10, 30, step=1, key="os_min_slope",
        disabled=not os_is_custom,
        help="迴歸斜率×252÷TL；0 表示斜率為正（上升趨勢）才入選，"
             "拉到 -10 可看斜率為負的跌深股")
    os_max_z = st.slider(
        "位階 z 上限（TL-1SD = -1）", -3.0, 0.0, step=0.25, key="os_max_z",
        disabled=not os_is_custom,
        help="z =（現價 - TL）÷ 標準差；-1 為 TL-1SD、-2 為 TL-2SD（特價區），越低跌越深")
with os_col2:
    os_min_dd = st.slider(
        "近120日最大回檔下限 %", 10, 60, step=5, key="os_min_dd",
        disabled=not os_is_custom,
        help="跌深低點相對其前 120 日高點的最大跌幅；25 表示至少跌 25%")
    os_rebound_min = st.slider(
        "距低點反彈下限 %", 0, 50, step=5, key="os_rebound_min",
        disabled=not os_is_custom,
        help="0 = 還在坑底也算；10 = 已自跌深低點反彈至少 10%（開始反彈）")
    os_rebound_max = st.slider(
        "距低點反彈上限 %", 10, 100, step=5, key="os_rebound_max",
        disabled=not os_is_custom,
        help="反彈太多代表已漲回，配合位階 z 上限一起看是否仍在低位階")
with os_col3:
    os_min_avg_vol = st.slider(
        "最低 20 日均量（張）", 0, 5000, step=50, key="os_min_avg_vol",
        disabled=not os_is_custom)
    os_min_yield = st.slider(
        "最低殖利率 %（0 = 不限）", 0.0, 8.0, step=0.5, key="os_min_yield",
        disabled=not os_is_custom,
        help="官方最新股利/殖利率快照；抓取失敗時不套用並警告")
    os_exclude_fin = st.toggle(
        "排除金融股", key="os_exclude_fin", disabled=not os_is_custom)
    os_dividend_only = st.toggle(
        "只看有配息", key="os_dividend_only", disabled=not os_is_custom,
        help="最新股利年度有現金或股票股利（證交所/櫃買 OpenAPI），建議開啟")
    os_exclude_risk = st.toggle(
        "排除處置/全額交割/營收大衰退", key="os_exclude_risk",
        disabled=not os_is_custom,
        help="排除處置中、變更交易（全額交割）、近一月營收年減逾 30% 的股票，建議開啟")
    os_below_2sd = st.toggle(
        "近120日曾跌破 TL-2SD", key="os_below_2sd",
        disabled=not os_is_custom,
        help="近120日最低z ≤ -2（每日 z 用當日自己的 TL/SD 計算）；"
             "歷史不足 1,001 個交易日（約 4 年）、無法算完整最低z且"
             "現價未在 TL-2SD 以下者，開啟時不列入"
             "（現位階z ≤ -2 者視為曾跌破、照常列入）")
    os_intraday = st.toggle(
        "⚡ 盤中即時價掃描", value=True, key="os_intraday",
        help="盤中（09:00–13:30）以即時市價（鉅亨 cnyes 為主、證交所 MIS 補漏）"
             "作為今日價格重算位階/回檔/反彈；成交量為實際量，量比以累計量"
             "估算全日量；非盤中自動退回收盤")

if st.button("📉 開始跌深反彈掃描", type="primary", key="os_scan_btn"):
    _os_universe_status = None
    if os_scope.startswith("全市場"):
        with st.spinner("取得上市櫃股票清單中…"):
            _os_stock_list, _os_universe_status = _get_stock_list()
        if not _os_stock_list:
            st.error("無法取得股票清單（證交所/櫃買中心 OpenAPI 連線失敗），請稍後再試。")
            _os_stock_list = []
        elif not _os_universe_status["complete"]:
            st.warning(f"⚠️ {_os_universe_status['message']}；"
                       "清單來源暫時異常，結果不完整，請稍後重新掃描。")
    else:
        try:
            _os_industry_by_ticker = {
                s["ticker"]: s["industry"] for s in _get_stock_list()[0]
            }
        except Exception:
            _os_industry_by_ticker = {}
        _os_stock_list = [
            {
                "code": t.split(".")[0],
                "name": n,
                "ticker": t,
                "market": "追蹤清單",
                "industry": _os_industry_by_ticker.get(t, ""),
            }
            for t, n in st.session_state.watchlist_dict.items()
            if t.endswith((".TW", ".TWO"))
        ]
        if not _os_stock_list:
            st.warning("追蹤清單中沒有台股上市櫃股票（.TW/.TWO）。")

    if _os_stock_list:
        _os_tuples = tuple(
            (s["code"], s["name"], s["ticker"], s["market"], s["industry"])
            for s in _os_stock_list
        )
        _os_quotes, _os_intraday_info = _intraday_decision(
            _os_tuples, os_intraday)
        _os_bar = st.progress(
            0, text=f"掃描中…共 {len(_os_tuples)} 檔（首次約需數分鐘）")
        _os_dfs = []
        _os_stats = {"total": len(_os_tuples), "ok": 0, "failed": 0,
                     "intraday_applied": 0}
        try:
            for _start in range(0, len(_os_tuples), 200):
                _chunk = _os_tuples[_start:_start + 200]
                # 與強勢突破/低基期 N=3 共用歷史快取（years=3）
                _histories = _cached_history_chunk(_chunk, 3, False)
                _chunk_list = [
                    {"code": c, "name": n, "ticker": tk, "market": m,
                     "industry": i}
                    for c, n, tk, m, i in _chunk
                ]
                _chunk_df, _chunk_stats = (
                    oversold_metrics_from_histories(
                        _chunk_list, _histories,
                        intraday_quotes=_os_quotes))
                if not _chunk_df.empty:
                    _os_dfs.append(_chunk_df)
                _os_stats["ok"] += _chunk_stats["ok"]
                _os_stats["failed"] += _chunk_stats["failed"]
                _os_stats["intraday_applied"] += _chunk_stats["intraday_applied"]
                _done = min(_start + 200, len(_os_tuples))
                _os_bar.progress(
                    _done / len(_os_tuples),
                    text=f"掃描中…{_done}/{len(_os_tuples)} 檔")
            st.session_state.oversold_metrics = (
                pd.concat(_os_dfs, ignore_index=True) if _os_dfs
                else pd.DataFrame()
            )
            st.session_state.oversold_stats = _os_stats
            st.session_state.oversold_scope = os_scope
            st.session_state.oversold_universe_status = _os_universe_status
            if (_os_intraday_info["applied"]
                    and _os_stats["intraday_applied"] == 0):
                _os_intraday_info = {
                    **_os_intraday_info, "applied": False,
                    "message": "盤中即時價未能套用，本次以收盤價掃描。"}
            st.session_state.oversold_intraday = _os_intraday_info
        except Exception as e:
            st.error(f"跌深反彈掃描失敗：{e}")
        _os_bar.empty()

if "oversold_metrics" in st.session_state:
    _os_metrics = st.session_state.oversold_metrics
    _os_stats = st.session_state.get("oversold_stats", {})
    if _os_metrics.empty:
        st.warning("本次掃描沒有取得任何股票資料（可能被 Yahoo 限流），請稍後再試。")
    else:
        _os_date = _os_metrics["資料日期"].max()
        st.caption(
            f"{st.session_state.get('oversold_scope', '全市場')}掃描"
            f"｜涵蓋 {_os_stats.get('total', 0)} 檔，"
            f"成功 {_os_stats.get('ok', 0)} 檔，失敗/資料不足 "
            f"{_os_stats.get('failed', 0)} 檔｜資料日期：{_os_date}"
        )
        _os_intraday_info = st.session_state.get("oversold_intraday") or {}
        if _os_intraday_info.get("applied"):
            st.caption(
                f"⚡ 盤中即時價掃描｜報價時間 {_os_intraday_info.get('trade_date')} "
                f"{_os_intraday_info.get('quote_time')}（{_os_intraday_info.get('source') or '即時價'}，"
                f"套用 {_os_stats.get('intraday_applied', 0)} 檔）；"
                "成交量為實際量，量比以累計量估算全日量，僅供參考。"
            )
        elif _os_intraday_info.get("message"):
            st.caption(_os_intraday_info["message"])
        _os_universe = st.session_state.get("oversold_universe_status") or {}
        if _os_universe and not _os_universe.get("complete"):
            st.warning(f"⚠️ {_os_universe.get('message', '清單不完整')}；"
                       "結果不完整，請稍後重新掃描。")

        # 股利/殖利率（官方快照，抓取失敗降級不擋篩選）
        _os_div_info, _os_div_ok = _cached_dividend_info()
        _os_work = _os_metrics.copy()
        if "近120日最低z" not in _os_work.columns:
            # 舊版掃描留下的資料沒有此欄：補空欄避免報錯，
            # 開啟曾跌破開關時會全數排除，需重新掃描才有值
            _os_work["近120日最低z"] = None
            st.caption("本次結果為舊版掃描資料（無近120日最低z），"
                       "開啟「近120日曾跌破 TL-2SD」前請先重新掃描。")
        if _os_div_ok:
            def _os_yield_of(r):
                d = _os_div_info.get(str(r["代號"]), {})
                if d.get("yield_pct") is not None:
                    return round(d["yield_pct"], 2)
                return (round(d.get("cash", 0.0) / r["現價"] * 100, 2)
                        if r["現價"] else None)
            _os_work["殖利率%"] = _os_work.apply(_os_yield_of, axis=1)
        else:
            _os_work["殖利率%"] = None
            if os_dividend_only or os_min_yield > 0:
                st.warning("股利資料抓取失敗（證交所/櫃買 OpenAPI），"
                           "本次未套用「只看有配息」與殖利率門檻。")
        # 利空排除（全部來源失敗時降級）
        _os_risk, _os_risk_ok = set(), 0
        if os_exclude_risk:
            _os_risk, _os_risk_ok = _cached_risk_exclusions()
            if not _os_risk_ok:
                st.warning("利空清單抓取失敗（證交所/櫃買 OpenAPI），"
                           "本次未套用利空排除。")
        _os_result = filter_oversold(
            _os_work,
            min_slope_ann=float(os_min_slope),
            max_z=float(os_max_z),
            min_drawdown=float(os_min_dd),
            rebound_min=float(os_rebound_min),
            rebound_max=float(os_rebound_max),
            min_avg_vol=int(os_min_avg_vol),
            exclude_financial=bool(os_exclude_fin),
            dividend_info=_os_div_info if _os_div_ok else None,
            require_dividend=bool(os_dividend_only),
            min_yield=float(os_min_yield) if _os_div_ok else 0.0,
            risk_codes=_os_risk if _os_risk_ok else None,
            exclude_risk=bool(os_exclude_risk),
            require_below_2sd=bool(os_below_2sd),
        )
        st.markdown(f"### 跌深反彈候選結果：{len(_os_result)} 檔")
        if _os_result.empty:
            st.info(
                "沒有符合條件的股票。可放寬斜率下限（拉到 -10 看斜率為負者）、"
                "位階 z 上限、回檔下限或反彈區間，或關閉只看有配息/利空排除/"
                "近120日曾跌破 TL-2SD 再看（不用重新掃描）；上市未滿約 2 年者"
                "資料不足、不在掃描結果內，歷史不足約 4 年且現價未在 TL-2SD "
                "以下者開啟曾跌破開關時不列入。"
            )
        else:
            _os_cols = [
                "代號", "名稱", "產業", "現價", "五線譜位階", "偏離TL%",
                "位階z", "近120日最低z", "斜率年化%", "近120日最大回檔%",
                "距近120日高點%", "跌深低點日期", "距低點反彈%", "殖利率%",
                "跌深分數", "觸發訊號",
            ]
            st.dataframe(
                _os_result[_os_cols],
                width="stretch",
                hide_index=True,
                column_config={
                    "跌深分數": st.column_config.ProgressColumn(
                        "跌深分數", min_value=0, max_value=100, format="%d"),
                    "偏離TL%": st.column_config.NumberColumn(format="%+.1f%%"),
                    "位階z": st.column_config.NumberColumn(format="%.2f"),
                    "近120日最低z": st.column_config.NumberColumn(format="%.2f"),
                    "斜率年化%": st.column_config.NumberColumn(format="%+.1f%%"),
                    "近120日最大回檔%": st.column_config.NumberColumn(
                        format="%.1f%%"),
                    "距近120日高點%": st.column_config.NumberColumn(
                        format="%.1f%%"),
                    "距低點反彈%": st.column_config.NumberColumn(
                        format="%+.1f%%"),
                    "殖利率%": st.column_config.NumberColumn(format="%.2f%%"),
                },
            )
            st.download_button(
                "⬇️ 下載跌深反彈候選結果 CSV",
                data=_os_result[_os_cols + ["ticker", "資料日期"]]
                .to_csv(index=False).encode("utf-8-sig"),
                file_name=f"oversold_candidates_{_os_date}.csv",
                mime="text/csv",
                key="os_csv_btn",
            )
            _render_pick_buttons(
                _os_result.reset_index(drop=True),
                "oversold",
                [
                    f"{row['代號']} {row['名稱']}（跌深分數 {row['跌深分數']}）"
                    for _, row in _os_result.iterrows()
                ],
            )


# ==================================================
# 🔺 K線強訊號（v1.18.0 同步；v1.18.1 一次掃描算三週期同步）
# 全市場掃主畫面三角形強訊號（分數 5-7），日/週/月三週期。
# 訊號定義沿用主畫面（買進三觸發/賣出鏡像、0-7分），以 6 年
# 歷史計算（月K MA24+MACD/KD 暖機；主畫面回測年數不同時訊號
# 可能略有差異）。週/月未收完標「形成中」，只看已確認可開關
# （預設關）。一次掃描同時算日/週/月三週期（共用同一份歷史），
# 切換週期即時套用不用重新掃描；切換範圍（全市場/僅追蹤清單）
# 母體不同、仍需重新掃描。不寫每日快照。
# ==================================================
st.divider()
st.markdown("## 🔺 K線強訊號")
st.caption(
    "掃全市場主畫面K線三角形強訊號（分數 5–7，滿分 7）：買進觸發為剛站上"
    "快線紅K／MACD金叉／KD低檔金叉，賣出為鏡像；MA 日10/20/60、"
    "週13/26/52、月6/12/24。以 6 年歷史計算（月K暖機需要；主畫面回測"
    "年數不同時訊號可能略有差異）。週/月K未收完的最新一根標「形成中"
    "（未收完，可能消失）」，已收完標「已確認」；一次掃描同時算日/週/月"
    "三週期，切換週期/方向/分數/新鮮度/開關即時套用不用重新掃描，"
    "切換範圍需重新掃描。"
)

ks_col1, ks_col2, ks_col3 = st.columns(3)
with ks_col1:
    ks_time_frame = st.radio(
        "週期", ["日", "週", "月"], index=1, horizontal=True,
        key="ks_time_frame",
        help="訊號所屬K線週期；預設週（回測週/月強訊號判斷力較佳，"
             "日K強買進短線反向、只適合看名單）")
    ks_direction = st.radio(
        "方向", ["強買進", "強賣出", "兩者"], index=0, horizontal=True,
        key="ks_direction")
    ks_scope = st.radio(
        "篩選範圍",
        ["全市場（上市櫃普通股）", "僅追蹤清單"],
        horizontal=False,
        key="ks_scope",
        help="僅追蹤清單只含台股上市櫃標的（.TW/.TWO），指數/美股不列入",
    )
with ks_col2:
    ks_min_score = st.radio(
        "最低分數", [5, 6, 7], index=0, horizontal=True,
        key="ks_min_score",
        help="強訊號為 5–7 分（均線排列3＋快線斜率1＋MACD交叉1＋"
             "KD交叉1＋長紅/長黑K 1）")
    ks_freshness = st.selectbox(
        "新鮮度",
        ["最新一根", "最近3根", "最近5根", "最近10根"],
        index=0, key="ks_freshness",
        help="訊號出現在最近幾根K棒內（含最新一根）；結果表「幾根前」"
             "0 = 最新一根")
    ks_max_bars = {"最新一根": 1, "最近3根": 3, "最近5根": 5,
                   "最近10根": 10}[ks_freshness]
with ks_col3:
    ks_min_avg_vol = st.toggle(
        "20日均量 ≥500張", value=True, key="ks_min_avg_vol")
    ks_exclude_fin = st.toggle(
        "排除金融股", value=True, key="ks_exclude_fin")
    ks_only_confirmed = st.toggle(
        "只看已確認", value=False, key="ks_only_confirmed",
        help="關閉（預設）：形成中的週/月K訊號也顯示並標示；"
             "開啟：只顯示已收完K棒的訊號")
    ks_intraday = st.toggle(
        "⚡ 盤中即時價掃描", value=True, key="ks_intraday",
        help="盤中（09:00–13:30）以即時市價（鉅亨 cnyes 為主、證交所 MIS 補漏）"
             "作為今日價格重算訊號，日/週/月形成中訊號會盤中跳動；"
             "非盤中自動退回收盤")

if st.button("🔺 開始K線強訊號掃描", type="primary", key="ks_scan_btn"):
    _ks_universe_status = None
    if ks_scope.startswith("全市場"):
        with st.spinner("取得上市櫃股票清單中…"):
            _ks_stock_list, _ks_universe_status = _get_stock_list()
        if not _ks_stock_list:
            st.error("無法取得股票清單（證交所/櫃買中心 OpenAPI 連線失敗），請稍後再試。")
            _ks_stock_list = []
        elif not _ks_universe_status["complete"]:
            st.warning(f"⚠️ {_ks_universe_status['message']}；"
                       "清單來源暫時異常，結果不完整，請稍後重新掃描。")
    else:
        try:
            _ks_industry_by_ticker = {
                s["ticker"]: s["industry"] for s in _get_stock_list()[0]
            }
        except Exception:
            _ks_industry_by_ticker = {}
        _ks_stock_list = [
            {
                "code": t.split(".")[0],
                "name": n,
                "ticker": t,
                "market": "追蹤清單",
                "industry": _ks_industry_by_ticker.get(t, ""),
            }
            for t, n in st.session_state.watchlist_dict.items()
            if t.endswith((".TW", ".TWO"))
        ]
        if not _ks_stock_list:
            st.warning("追蹤清單中沒有台股上市櫃股票（.TW/.TWO）。")

    if _ks_stock_list:
        _ks_tuples = tuple(
            (s["code"], s["name"], s["ticker"], s["market"], s["industry"])
            for s in _ks_stock_list
        )
        _ks_quotes, _ks_intraday_info = _intraday_decision(
            _ks_tuples, ks_intraday)
        _ks_bar = st.progress(
            0, text=f"掃描中…共 {len(_ks_tuples)} 檔（首次約需數分鐘）")
        _ks_dfs = []
        _ks_stats = {"total": len(_ks_tuples), "ok": 0, "failed": 0,
                     "intraday_applied": 0, "lagging": 0,
                     "data_date": None,
                     "by_time_frame": {tf: {"ok": 0, "failed": 0}
                                       for tf in ("日", "週", "月")}}
        try:
            for _start in range(0, len(_ks_tuples), 200):
                _chunk = _ks_tuples[_start:_start + 200]
                # 6 年歷史（月K暖機），與其他篩選的 3 年快取分開
                _histories = _cached_history_chunk(_chunk, 6, False)
                _chunk_list = [
                    {"code": c, "name": n, "ticker": tk, "market": m,
                     "industry": i}
                    for c, n, tk, m, i in _chunk
                ]
                # 一次算日/週/月三週期（共用同一份 6 年歷史），
                # 切換週期即時過濾、不用重新掃描
                _chunk_df, _chunk_stats = (
                    signal_metrics_from_histories(
                        _chunk_list, _histories,
                        intraday_quotes=_ks_quotes))
                if not _chunk_df.empty:
                    _ks_dfs.append(_chunk_df)
                _ks_stats["ok"] += _chunk_stats["ok"]
                _ks_stats["failed"] += _chunk_stats["failed"]
                _ks_stats["intraday_applied"] += _chunk_stats["intraday_applied"]
                _ks_stats["lagging"] += _chunk_stats["lagging"]
                for _tf, _tf_stats in _chunk_stats.get(
                        "by_time_frame", {}).items():
                    _ks_stats["by_time_frame"][_tf]["ok"] += _tf_stats["ok"]
                    _ks_stats["by_time_frame"][_tf]["failed"] += (
                        _tf_stats["failed"])
                if _chunk_stats.get("data_date"):
                    _ks_stats["data_date"] = max(
                        _ks_stats["data_date"] or "",
                        _chunk_stats["data_date"])
                _done = min(_start + 200, len(_ks_tuples))
                _ks_bar.progress(
                    _done / len(_ks_tuples),
                    text=f"掃描中…{_done}/{len(_ks_tuples)} 檔")
            st.session_state.signal_metrics = (
                pd.concat(_ks_dfs, ignore_index=True) if _ks_dfs
                else pd.DataFrame()
            )
            st.session_state.signal_stats = _ks_stats
            st.session_state.signal_scope = ks_scope
            st.session_state.signal_universe_status = _ks_universe_status
            if (_ks_intraday_info["applied"]
                    and _ks_stats["intraday_applied"] == 0):
                _ks_intraday_info = {
                    **_ks_intraday_info, "applied": False,
                    "message": "盤中即時價未能套用，本次以收盤價掃描。"}
            st.session_state.signal_intraday = _ks_intraday_info
        except Exception as e:
            st.error(f"K線強訊號掃描失敗：{e}")
        _ks_bar.empty()

if "signal_metrics" in st.session_state:
    _ks_metrics = st.session_state.signal_metrics
    _ks_stats = st.session_state.get("signal_stats", {})
    _ks_tf_stats = (_ks_stats.get("by_time_frame") or {}).get(
        ks_time_frame, _ks_stats)
    if _ks_stats.get("ok", 0) == 0:
        st.warning("本次掃描沒有取得任何股票資料（可能被 Yahoo 限流），請稍後再試。")
    else:
        _ks_date = _ks_stats.get("data_date") or "—"
        st.caption(
            f"{st.session_state.get('signal_scope', '全市場')}掃描"
            f"｜日/週/月三週期｜涵蓋 {_ks_stats.get('total', 0)} 檔，"
            f"{ks_time_frame}K成功 {_ks_tf_stats.get('ok', 0)} 檔，"
            f"失敗/資料不足 {_ks_tf_stats.get('failed', 0)} 檔"
            f"｜資料日期：{_ks_date}"
        )
        if _ks_stats.get("lagging"):
            st.caption(
                f"⚠️ {_ks_stats['lagging']} 檔資料日期落後 {_ks_date}、"
                "已排除不列入（避免把舊資料當最新訊號），名單為下限。")
        if st.session_state.get("signal_scope") != ks_scope:
            st.caption(
                f"目前顯示為{st.session_state.get('signal_scope')}掃描結果；"
                f"已切換到{ks_scope}，請按「開始K線強訊號掃描」重新掃描"
                "（切換週期不用重新掃描）。")
        _ks_intraday_info = st.session_state.get("signal_intraday") or {}
        if _ks_intraday_info.get("applied"):
            st.caption(
                f"⚡ 盤中即時價掃描｜報價時間 {_ks_intraday_info.get('trade_date')} "
                f"{_ks_intraday_info.get('quote_time')}（{_ks_intraday_info.get('source') or '即時價'}，"
                f"套用 {_ks_stats.get('intraday_applied', 0)} 檔）；"
                "日/週/月形成中訊號會隨即時價跳動。"
            )
        elif _ks_intraday_info.get("message"):
            st.caption(_ks_intraday_info["message"])
        _ks_universe = st.session_state.get("signal_universe_status") or {}
        if _ks_universe and not _ks_universe.get("complete"):
            st.warning(f"⚠️ {_ks_universe.get('message', '清單不完整')}；"
                       "結果不完整，請稍後重新掃描。")

        _ks_result = filter_strong_signals(
            _ks_metrics,
            direction=ks_direction,
            min_score=int(ks_min_score),
            max_bars=int(ks_max_bars),
            exclude_financial=bool(ks_exclude_fin),
            min_avg_vol=500 if ks_min_avg_vol else 0,
            only_confirmed=bool(ks_only_confirmed),
            time_frame=ks_time_frame,
        )
        st.markdown(
            f"### {ks_time_frame}K強訊號結果：{len(_ks_result)} 檔")
        if _ks_result.empty:
            st.info(
                "沒有符合條件的股票。可放寬最低分數、新鮮度（最近10根）、"
                "方向改兩者，或關閉均量/排除金融股/只看已確認再看"
                "（不用重新掃描）；資料日期落後、歷史不足（日K少於 80 個"
                "交易日或週/月K棒少於 30 根）者不在掃描結果內。"
            )
        else:
            _ks_cols = [
                "代號", "名稱", "產業", "現價", "方向", "分數",
                "觸發原因", "幾根前", "訊號日期", "狀態", "20日均量(張)",
            ]
            st.dataframe(
                _ks_result[_ks_cols],
                width="stretch",
                hide_index=True,
                column_config={
                    "分數": st.column_config.ProgressColumn(
                        "分數", min_value=0, max_value=7, format="%d"),
                },
            )
            st.download_button(
                "⬇️ 下載K線強訊號結果 CSV",
                data=_ks_result[_ks_cols + ["ticker", "資料日期"]]
                .to_csv(index=False).encode("utf-8-sig"),
                file_name=f"strong_signals_{ks_time_frame}_{_ks_date}.csv",
                mime="text/csv",
                key="ks_csv_btn",
            )
            _render_pick_buttons(
                _ks_result.reset_index(drop=True),
                "strong_signal",
                [
                    f"{row['代號']} {row['名稱']}（{row['方向']} "
                    f"{row['分數']}分，{row['幾根前']}根前，{row['狀態']}）"
                    for _, row in _ks_result.iterrows()
                ],
            )
