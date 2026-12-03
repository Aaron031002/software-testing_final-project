# timeutils 等價類與邊界值

狀態：AI 起草，專題作者於 2026-12-03 審查，沒有修改。預期行為取自 docstring；標「未載明」的項目不可寫成斷言。

## DR daterange(start, stop, step=1, inclusive=False)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| DR-EP1 | 有效 | step 為正整數天數，stop 在 start 之後 | 由 start 遞增，不含 stop |
| DR-EP2 | 有效 | step 為負整數，stop 在 start 之前 | 由 start 遞減，不含 stop |
| DR-EP3 | 有效 | step 為 timedelta | 依 timedelta 前進 |
| DR-EP4 | 有效 | step 為 (年, 月, 日) tuple | 依年月日前進 |
| DR-EP5 | 有效 | stop=None | 無限序列（只取前幾個） |
| DR-EP6 | 無效 | start 不是 date | TypeError |
| DR-EP7 | 無效 | stop 不是 date 也不是 None | TypeError |
| DR-EP8 | 無效 | step 不前進：0、(0, 1, -31) | ValueError |
| DR-EP9 | 有效 | step 方向與 stop 相反 | 空序列 |
| DR-BV1 | 邊界 | stop 等於 start，inclusive 分別為 False、True | 空序列；只有 start |
| DR-BV2 | 邊界 | stop 為 start 加 1 天，inclusive=False | 只有 start |
| DR-BV3 | 邊界 | inclusive=True，step 剛好落在 stop | 包含 stop |
| DR-BV4 | 邊界 | inclusive=True，step 沒有落在 stop（差 1 天） | 不包含 stop，也不超過 stop |
| DR-BV5 | 邊界 | 1/31 起，step=(0, 1, 0) | 不拋錯，每月一個日期，日數不超過該月月底 |
| DR-BV6 | 邊界 | 每日前進跨過 2/28：閏年與平年 | 閏年含 2/29，平年不含 |
| DR-BV7 | 邊界 | 以月前進跨過 12 月到 1 月 | 年份加 1 |

## IP isoparse(iso_str)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| IP-EP1 | 有效 | 無時區的 isoformat() 字串 | naïve datetime，與原值相等 |
| IP-EP2 | 有效 | 結尾 Z | tzinfo 為 UTC |
| IP-EP3 | 有效 | +HH:MM 與 -HHMM | 對應正負位移 |
| IP-EP4 | 無效 | 非日期文字、空字串 | ValueError |
| IP-BV1 | 邊界 | 小數秒 3 位（.851）、6 位、1 位 | 851000、原值、補零到 6 位 |
| IP-BV2 | 邊界 | 小數秒 7 位以上 | 截斷到微秒 |
| IP-BV3 | 邊界 | 時區 +00:00、+23:59、-23:59 | 正確位移 |
| IP-BV4 | 邊界 | 時區含秒 +05:30:15 | 位移含 15 秒 |
| IP-BV5 | 邊界 | 23:59:59 有效；24:00:00 的小時超出範圍 | 正確值；ValueError |

## PT parse_timedelta(text)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| PT-EP1 | 有效 | w、d、h、m、s 縮寫各一 | 對應 timedelta |
| PT-EP2 | 有效 | 完整單字與空白：2 weeks 1 day | 15 天 |
| PT-EP3 | 有效 | 帶小數：3.5m、.5h | 正確換算 |
| PT-EP4 | 有效 | 負值：-1.5 weeks 3m 20s | 只有該項為負 |
| PT-EP5 | 無效 | 未知單位：5 years、3x | ValueError |
| PT-EP6 | 無效 | 沒有數值或單位的文字：abc、5 | ValueError |
| PT-BV1 | 邊界 | 空字串、只有空白 | timedelta(0) |
| PT-BV2 | 邊界 | 0s、0.0d | timedelta(0) |
| PT-BV3 | 邊界 | 科學記號 1e3s | 1000 秒 |

## DT decimal_relative_time(d, other=None, ndigits=0, cardinalize=True)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| DT-EP1 | 有效 | d 早於 other | 正值與單位 |
| DT-EP2 | 有效 | d 晚於 other | 負值與單位 |
| DT-EP3 | 有效 | cardinalize=False | 單位維持單數 |
| DT-EP4 | 有效 | other=None，d 為 naïve 與 aware | 以目前 UTC 時間比較，不拋錯 |
| DT-BV1 | 邊界 | 差 0 秒 | 0.0 與 seconds |
| DT-BV2 | 邊界 | 剛好 1 秒、1 小時、1 天的差 | 數值 1.0，單位為單數 |
| DT-BV3 | 邊界 | ndigits=0 與 ndigits=1，差 900 天 | 四捨五入位數正確 |
| DT-BV4 | 邊界 | 差 59 秒、60 秒、61 秒；59 分、60 分 | 單位切換處：60 秒為分鐘、60 分為小時 |

## RT relative_time(d, other=None, ndigits=0)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| RT-EP1 | 有效 | 過去時間 | 結尾 ago |
| RT-EP2 | 有效 | 未來時間 | 結尾 from now，數值不帶負號 |
| RT-BV1 | 邊界 | 差 0 秒 | 0 seconds ago |
| RT-BV2 | 邊界 | 剛好 1 單位與 2 單位 | 單數與複數 |
| RT-BV3 | 邊界 | ndigits=1 時整數值 | 不顯示 .0（1 week from now） |

## TS dt_to_timestamp(dt)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| TS-EP1 | 有效 | naïve datetime | 視為 UTC |
| TS-EP2 | 有效 | aware datetime（非 UTC） | 換算成 UTC 的 timestamp |
| TS-EP3 | 有效 | 有 tzinfo 但 utcoffset() 為 None | 視為 naïve |
| TS-BV1 | 邊界 | epoch 當下、前 1 秒、後 1 秒 | 0.0、-1.0、1.0 |
| TS-BV2 | 邊界 | 含 1 微秒 | 保留小數 |

## SD strpdate(string, format)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| SD-EP1 | 有效 | 只有日期的格式 | date 物件（不是 datetime） |
| SD-EP2 | 有效 | 含時間的格式 | 忽略時間 |
| SD-EP3 | 無效 | 字串與格式不符 | ValueError |
| SD-BV1 | 邊界 | 2016-02-29 與 2015-02-29 | 有效；ValueError |
| SD-BV2 | 邊界 | 23:59:59.999999 | 日期不進位 |
