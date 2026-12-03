"""Arm A: written by hand, without AI. Module boltons.urlutils."""

import pytest

from boltons import urlutils



# ===== PH parse_host(host) =====
# PH-EP1: 一般網域名稱 -> (None, host)
# PH-EP2: IPv4 -> (AF_INET, host)
# PH-EP3: 方括號 IPv6 -> (AF_INET6, 去掉方括號的位址)
# PH-EP4: 方括號內不是有效 IPv6：[::zz] -> URLParseError
# PH-BV1: 空字串、None -> (None, '')
# PH-BV2: 255.255.255.255 與 256.0.0.1 -> AF_INET；None（視為名稱）
# PH-BV3: 最短的 IPv6 [::] -> (AF_INET6, '::')


# ===== PU parse_url(url_text) =====
# PU-EP1: scheme、userinfo、host、port、path、query、fragment 齊全 -> 各欄位正確
# PU-EP2: 相對路徑 url -> 只有 path
# PU-EP3: IPv6 主機，有 port 與沒有 port -> host 去方括號，port 正確或 None
# PU-EP4: port 不是整數 -> URLParseError
# PU-EP5: 只有 username、沒有 password -> password 為空字串或 None（未載明，只斷言 username）
# PU-BV1: port 0、1、65535 -> 整數原值（0 不可被丟掉）
# PU-BV2: 冒號後 port 為空：http://a:/ -> port 為 None
# PU-BV3: 空字串 -> 不拋錯，host 為空
# PU-BV4: password 含 @ 或 :（最後一個 @ 才是分隔） -> username、password、host 切分正確


# ===== QS parse_qsl(qs, keep_blank_values=True, encoding='utf8') =====
# QS-EP1: a=1&b=2 -> 依序的 (key, value)
# QS-EP2: 以分號分隔 -> 與 & 相同
# QS-EP3: 加號與 %20 -> 解成空白
# QS-EP4: 重複的 key -> 全部保留且順序不變
# QS-BV1: 空字串、只有 && -> []
# QS-BV2: a=、a，keep_blank_values=True -> value 為 None
# QS-BV3: a=、a，keep_blank_values=False -> 略過
# QS-BV4: value 內含 =：a=b=c -> ('a', 'b=c')


# ===== RP resolve_path_parts(path_parts) =====
# RP-EP1: 沒有點段 -> 不變
# RP-EP2: 中間的 . -> 移除
# RP-EP3: 中間的 .. -> 移除前一段
# RP-BV1: 空序列 -> []
# RP-BV2: 結尾為 . 或 .. -> 結果以空字串結尾（保留斜線）
# RP-BV3: .. 比可移除的段數多 1，且為根路徑 -> 不會移除根（第一個空字串）


# ===== FL find_all_links(text, with_text=False, default_scheme='https', schemes=()) =====
# FL-EP1: 文字中一個、多個連結 -> 依序的 URL
# FL-EP2: with_text=True -> 文字與 URL 交錯，接起來涵蓋全文
# FL-EP3: www. 開頭沒有 scheme -> 套用 default_scheme
# FL-EP4: default_scheme=False -> 沒有 scheme 的不算連結
# FL-EP5: schemes 限制 -> 不符的 scheme 不回傳；with_text 時保留成文字
# FL-EP6: port 壞掉的連結 -> 不拋錯，不回傳該連結
# FL-BV1: 空字串 -> []
# FL-BV2: 整段文字就是連結，with_text=True -> 只有一個 URL，沒有空字串
# FL-BV3: 連結後緊接標點 -> 標點不屬於連結


# ===== UQ unquote(string, encoding='utf-8', errors='replace') =====
# UQ-EP1: 沒有 % -> 原字串
# UQ-EP2: %20、UTF-8 多位元組 -> 正確字元
# UQ-EP3: encoding=latin-1 -> 依該編碼解碼
# UQ-EP4: 無效 UTF-8，errors 為 replace 與 strict -> U+FFFD；UnicodeDecodeError
# UQ-BV1: 空字串 -> ''
# UQ-BV2: 結尾只有 %、%2 -> 保留原文
# UQ-BV3: encoding=None、errors=None -> 使用預設


# ===== UB unquote_to_bytes(string) =====
# UB-EP1: str 與 bytes 輸入 -> 相同的 bytes
# UB-EP2: 大寫與小寫十六進位 -> 相同結果
# UB-EP3: %zz 非十六進位 -> 保留原文
# UB-BV1: '' 與 b'' -> b''
# UB-BV2: %00、%ff -> b'\x00'、b'\xff'
# UB-BV3: 結尾 %、%4 -> 保留原文


# ===== RS register_scheme(text, uses_netloc=None, default_port=None) =====
# RS-EP1: uses_netloc=True，有 port -> URL.default_port 為該值，uses_netloc 為 True
# RS-EP2: uses_netloc=False -> URL.uses_netloc 為 False
# RS-EP3: uses_netloc=False 且有 port -> ValueError
# RS-EP4: port 無法轉整數 -> ValueError
# RS-EP5: uses_netloc 不是 True、False、None -> ValueError
# RS-BV1: default_port=0 與字串 '8080' -> 0；8080
# RS-BV2: 同一 scheme 由 True 改成 False 再改回 -> 以最後一次為準
# RS-BV3: scheme 含大寫 -> 轉成小寫註冊


# ===== UT URL.to_text(full_quote=False) =====
# UT-EP1: 完整 URL -> 輸出等於輸入
# UT-EP2: 不用 netloc 的 scheme：mailto: -> 沒有 //
# UT-EP3: full_quote=True，非 ASCII 路徑 -> 只含 ASCII 且有百分比編碼
# UT-EP4: 設定 fragment 後 -> 結尾 #fragment
# UT-BV1: 空 URL -> ''
# UT-BV2: 沒有 path、path 為 / -> 兩者可區分
# UT-BV3: 有 host，path 不以 / 開頭（手動設 path_parts） -> 自動補 /


# ===== GA URL.get_authority(full_quote=False, with_userinfo=False) =====
# GA-EP1: 非預設 port -> host:port
# GA-EP2: with_userinfo=True：只有 user、user 加 password -> user@host；user:pw@host
# GA-EP3: IPv6 -> 方括號包住
# GA-EP4: 國際化網域，full_quote 為 True 與 False -> xn-- 形式；原文
# GA-BV1: port 等於預設（80）、差 1（81） -> 省略；顯示
# GA-BV2: port 為 0 -> 顯示 :0
# GA-BV3: 沒有 host -> ''
