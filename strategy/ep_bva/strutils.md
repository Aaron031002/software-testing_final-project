# strutils 等價類與邊界值

狀態：AI 起草，專題作者於 2026-12-03 審查，沒有修改。預期行為取自 docstring；標「未載明」的項目不可寫成斷言。

## SG singularize(word)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| SG-EP1 | 有效 | 規則變化 -s | 去掉 s |
| SG-EP2 | 有效 | 子音加 ies | 改成 y |
| SG-EP3 | 有效 | -sses | 去掉 es |
| SG-EP4 | 有效 | 不規則：feet | foot |
| SG-EP5 | 有效 | 已經是單數：glass、foot | 不變 |
| SG-EP6 | 有效 | 大小寫：全小寫、全大寫、首字大寫 | 保留樣式 |
| SG-BV1 | 邊界 | 空字串、只有空白 | 原樣回傳 |
| SG-BV2 | 邊界 | 母音加 ies 或 ys：monkeys | monkey |

## PL pluralize(word)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| PL-EP1 | 有效 | 一般名詞 | 加 s |
| PL-EP2 | 有效 | 子音加 y | 改成 ies |
| PL-EP3 | 有效 | 結尾 s、x、z、ch、sh | 加 es |
| PL-EP4 | 有效 | 不規則：foot；單複同形：sheep | feet；sheep |
| PL-EP5 | 有效 | 大小寫樣式 | 保留 |
| PL-BV1 | 邊界 | 空字串 | 原樣回傳 |
| PL-BV2 | 邊界 | 母音加 y：day | days |

## AC args2cmd(args, sep=' ')

預期可對照標準函式庫 `subprocess.list2cmdline`（docstring 說明源自 subprocess）。

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| AC-EP1 | 有效 | 沒有特殊字元 | 以 sep 連接 |
| AC-EP2 | 有效 | 含空白或 tab | 以雙引號包住 |
| AC-EP3 | 有效 | 含雙引號 | 前面加反斜線 |
| AC-EP4 | 有效 | 反斜線不在雙引號前 | 原樣 |
| AC-BV1 | 邊界 | 空 list；含空字串的 list | ''；'""' |
| AC-BV2 | 邊界 | 雙引號前有 1 個、2 個反斜線 | 反斜線加倍再加 \" |
| AC-BV3 | 邊界 | 需要引號且以反斜線結尾 | 結尾反斜線加倍 |

## EL ellipsize(text, max_len=160, *, ellipsis='…')

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| EL-EP1 | 有效 | 文字較短 | 不變 |
| EL-EP2 | 有效 | 文字較長且有空白 | 在空白處截斷，加省略號 |
| EL-EP3 | 有效 | 截斷處有標點 | 去掉結尾標點 |
| EL-EP4 | 有效 | 單一長字 | 在上限硬切 |
| EL-EP5 | 有效 | 數字中的小數點 | 數字保持完整 |
| EL-EP6 | 無效 | max_len 不大於省略號長度 | ValueError |
| EL-BV1 | 邊界 | 長度等於 max_len、多 1 | 不變；截斷 |
| EL-BV2 | 邊界 | max_len 為省略號長度加 1 | 長度不超過 max_len |
| EL-BV3 | 邊界 | 空白剛好在上限位置 | 保留完整的前一個字 |
| EL-BV4 | 邊界 | 任何結果 | 長度不超過 max_len |

## FI format_int_list(int_list, delim=',', range_delim='-', delim_space=False)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| FI-EP1 | 有效 | 不連續 | 逐一列出 |
| FI-EP2 | 有效 | 連續 | 收合為 min-max |
| FI-EP3 | 有效 | 未排序、有重複 | 排序並去除重複 |
| FI-EP4 | 有效 | 自訂 delim、range_delim、delim_space=True | 依設定輸出 |
| FI-BV1 | 邊界 | 空 list、1 個元素 | ''；該數 |
| FI-BV2 | 邊界 | 連續 2 個（最短範圍）、相差 2 | 1-2；1,3 |
| FI-BV3 | 邊界 | 範圍在結尾、單一值在結尾 | 最後一項正確 |
| FI-BV4 | 邊界 | 重複值在範圍內與單一值後 | 不影響結果 |

## CI complement_int_list(range_string, range_start=0, range_end=None, delim=',', range_delim='-')

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| CI-EP1 | 有效 | 只有 range_string | 0 到最大值之間缺少的數 |
| CI-EP2 | 有效 | 指定 range_start（含） | 從該數開始 |
| CI-EP3 | 有效 | 指定 range_end（不含） | 到該數之前 |
| CI-EP4 | 有效 | 自訂 delim、range_delim | 輸入與輸出都用該分隔 |
| CI-BV1 | 邊界 | 空字串 | '' |
| CI-BV2 | 邊界 | range_end 等於最大值、加 1、減 1 | 依不含規則 |
| CI-BV3 | 邊界 | range_start 等於 range_end、相差 1 | ''；最多一個數 |
| CI-BV4 | 邊界 | range_end 為 0 或負數 | '' |

## MR MultiReplace(sub_map, **kwargs) 與 sub(text)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| MR-EP1 | 有效 | dict 字串取代 | 全部取代 |
| MR-EP2 | 有效 | tuple 序列 | 依順序優先 |
| MR-EP3 | 有效 | 預設 regex=False，字串含 regex 特殊字元 | 當成一般文字 |
| MR-EP4 | 有效 | regex=True | 當成 pattern |
| MR-EP5 | 有效 | 已編譯且帶 IGNORECASE 的 pattern | 只對該 pattern 生效 |
| MR-BV1 | 邊界 | 空 sub_map | 原文 |
| MR-BV2 | 邊界 | 空文字 | '' |
| MR-BV3 | 邊界 | 互換：a 換 b、b 換 a | 一次完成，不會二次取代 |

## PI parse_int_list(range_string, delim=',', range_delim='-')

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| PI-EP1 | 有效 | 單一數與範圍混合 | 展開並排序 |
| PI-EP2 | 有效 | 未排序 | 排序 |
| PI-EP3 | 有效 | 自訂分隔 | 正確解析 |
| PI-EP4 | 無效 | 非數字 | ValueError |
| PI-BV1 | 邊界 | 空字串、結尾多一個逗號 | []；忽略空項 |
| PI-BV2 | 邊界 | 範圍起訖相同 5-5 | [5] |
| PI-BV3 | 邊界 | 範圍反向 8-5 | 5 到 8 |

## IR int_ranges_from_int_list(range_string, delim=',', range_delim='-')

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| IR-EP1 | 有效 | 混合 | tuple of tuples |
| IR-EP2 | 有效 | 自訂分隔 | 正確 |
| IR-BV1 | 邊界 | 空字串、單一數 | ()；((1, 1),) |
| IR-BV2 | 邊界 | 相鄰的範圍 1-2,3-4 | 合併為 (1, 4) |

## SL slugify(text, delim='_', lower=True, ascii=False)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| SL-EP1 | 有效 | 標點與空白混合 | 以 delim 連接 |
| SL-EP2 | 有效 | lower=False | 保留大小寫 |
| SL-EP3 | 有效 | ascii=True | 回傳 ASCII bytes |
| SL-EP4 | 有效 | 自訂 delim | 使用該分隔 |
| SL-BV1 | 邊界 | 空字串 | '' |
| SL-BV2 | 邊界 | 前後都是標點 | 前後沒有 delim |

## IS iter_splitlines(text)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| IS-EP1 | 有效 | \n、\r、\r\n 各種行尾 | 逐行 |
| IS-EP2 | 有效 | 其他行尾：\x0b、\f、\x85、 、  | 也切開 |
| IS-EP3 | 有效 | 回傳型別 | 迭代器，不是 list |
| IS-BV1 | 邊界 | 空字串 | 沒有任何元素 |
| IS-BV2 | 邊界 | 結尾有、沒有行尾 | 有行尾時最後多一個空字串 |
| IS-BV3 | 邊界 | 連續兩個行尾 | 中間一個空字串 |

## UW unwrap_text(text, ending='\n\n')

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| UW-EP1 | 有效 | 一段多行 | 合併為一行，以空白連接 |
| UW-EP2 | 有效 | 多段 | 以 ending 連接 |
| UW-EP3 | 有效 | ending=None | 段落 list |
| UW-BV1 | 邊界 | 空字串 | '' |
| UW-BV2 | 邊界 | 最後一段有、沒有結尾換行 | 最後一段都保留 |
| UW-BV3 | 邊界 | 段落間多於一個空行 | 未載明，不寫斷言 |

## BH bytes2human(nbytes, ndigits=0)

| 編號 | 類型 | 輸入條件 | 預期 |
| --- | --- | --- | --- |
| BH-EP1 | 有效 | 各單位的一般值 | 正確單位 |
| BH-EP2 | 有效 | ndigits=2 | 兩位小數 |
| BH-EP3 | 有效 | 負數 | 帶負號，單位依絕對值 |
| BH-EP4 | 無效 | inf、nan | ValueError |
| BH-BV1 | 邊界 | 0、1023、1024、1025 | 0B、1023B、1K、1K |
| BH-BV2 | 邊界 | 1024 的 2 次方減 1 | 進位顯示 1M，不是 1024K |
| BH-BV3 | 邊界 | 1024 的 8 次方與 9 次方 | 1Y；1024Y |
