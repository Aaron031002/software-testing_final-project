# 可追溯矩陣

由 `python -m bt.traceability` 產生：讀測試函式 docstring 裡的編號。
無效測試（在原版 boltons 上會失敗）不算覆蓋。

| 測試組 | 有對應測試的列 | 沒有對應測試的列 |
| --- | --- | --- |
| C/rep1 | 221/221 | 無 |
| C/rep2 | 220/221 | DR-BV7 |
| C/rep3 | 220/221 | SG-BV2 |

## C/rep1 逐列對應

| 編號 | 輸入條件 | 測試 |
| --- | --- | --- |
| PH-EP1 | 一般網域名稱 | `test_urlutils::test_parse_host_domain_name` |
| PH-EP2 | IPv4 | `test_urlutils::test_parse_host_ipv4` |
| PH-EP3 | 方括號 IPv6 | `test_urlutils::test_parse_host_bracketed_ipv6` |
| PH-EP4 | 方括號內不是有效 IPv6：[::zz] | `test_urlutils::test_parse_host_invalid_ipv6_raises` |
| PH-BV1 | 空字串、None | `test_urlutils::test_parse_host_empty` |
| PH-BV2 | 255.255.255.255 與 256.0.0.1 | `test_urlutils::test_parse_host_ipv4_boundaries` |
| PH-BV3 | 最短的 IPv6 [::] | `test_urlutils::test_parse_host_shortest_ipv6` |
| PU-EP1 | scheme、userinfo、host、port、path、query、fragment 齊全 | `test_urlutils::test_parse_url_full` |
| PU-EP2 | 相對路徑 url | `test_urlutils::test_parse_url_relative_path` |
| PU-EP3 | IPv6 主機，有 port 與沒有 port | `test_urlutils::test_parse_url_ipv6_with_and_without_port` |
| PU-EP4 | port 不是整數 | `test_urlutils::test_parse_url_non_integer_port_raises` |
| PU-EP5 | 只有 username、沒有 password | `test_urlutils::test_parse_url_username_only` |
| PU-BV1 | port 0、1、65535 | `test_urlutils::test_parse_url_port_boundaries` |
| PU-BV2 | 冒號後 port 為空：http://a:/ | `test_urlutils::test_parse_url_empty_port` |
| PU-BV3 | 空字串 | `test_urlutils::test_parse_url_empty_string` |
| PU-BV4 | password 含 @ 或 :（最後一個 @ 才是分隔） | `test_urlutils::test_parse_url_last_at_separates_userinfo` |
| QS-EP1 | a=1&b=2 | `test_urlutils::test_parse_qsl_basic` |
| QS-EP2 | 以分號分隔 | `test_urlutils::test_parse_qsl_semicolon` |
| QS-EP3 | 加號與 %20 | `test_urlutils::test_parse_qsl_plus_and_percent_space` |
| QS-EP4 | 重複的 key | `test_urlutils::test_parse_qsl_duplicate_keys` |
| QS-BV1 | 空字串、只有 && | `test_urlutils::test_parse_qsl_empty` |
| QS-BV2 | a=、a，keep_blank_values=True | `test_urlutils::test_parse_qsl_blank_values_kept` |
| QS-BV3 | a=、a，keep_blank_values=False | `test_urlutils::test_parse_qsl_blank_values_dropped` |
| QS-BV4 | value 內含 =：a=b=c | `test_urlutils::test_parse_qsl_equals_in_value` |
| RP-EP1 | 沒有點段 | `test_urlutils::test_resolve_no_dot_segments` |
| RP-EP2 | 中間的 . | `test_urlutils::test_resolve_single_dot_in_middle` |
| RP-EP3 | 中間的 .. | `test_urlutils::test_resolve_double_dot_in_middle` |
| RP-BV1 | 空序列 | `test_urlutils::test_resolve_empty_sequence` |
| RP-BV2 | 結尾為 . 或 .. | `test_urlutils::test_resolve_trailing_dot_keeps_slash` |
| RP-BV3 | .. 比可移除的段數多 1，且為根路徑 | `test_urlutils::test_resolve_does_not_unroot` |
| FL-EP1 | 文字中一個、多個連結 | `test_urlutils::test_find_all_links_one_and_many` |
| FL-EP2 | with_text=True | `test_urlutils::test_find_all_links_with_text` |
| FL-EP3 | www. 開頭沒有 scheme | `test_urlutils::test_find_all_links_default_scheme_applied` |
| FL-EP4 | default_scheme=False | `test_urlutils::test_find_all_links_default_scheme_disabled` |
| FL-EP5 | schemes 限制 | `test_urlutils::test_find_all_links_scheme_filter` |
| FL-EP6 | port 壞掉的連結 | `test_urlutils::test_find_all_links_broken_port_no_error` |
| FL-BV1 | 空字串 | `test_urlutils::test_find_all_links_empty_text` |
| FL-BV2 | 整段文字就是連結，with_text=True | `test_urlutils::test_find_all_links_text_is_only_link` |
| FL-BV3 | 連結後緊接標點 | `test_urlutils::test_find_all_links_trailing_punctuation_excluded` |
| UQ-EP1 | 沒有 % | `test_urlutils::test_unquote_no_percent` |
| UQ-EP2 | %20、UTF-8 多位元組 | `test_urlutils::test_unquote_space_and_utf8` |
| UQ-EP3 | encoding=latin-1 | `test_urlutils::test_unquote_latin1` |
| UQ-EP4 | 無效 UTF-8，errors 為 replace 與 strict | `test_urlutils::test_unquote_invalid_utf8` |
| UQ-BV1 | 空字串 | `test_urlutils::test_unquote_empty` |
| UQ-BV2 | 結尾只有 %、%2 | `test_urlutils::test_unquote_incomplete_escape` |
| UQ-BV3 | encoding=None、errors=None | `test_urlutils::test_unquote_none_encoding_and_errors_use_defaults` |
| UB-EP1 | str 與 bytes 輸入 | `test_urlutils::test_unquote_to_bytes_str_and_bytes` |
| UB-EP2 | 大寫與小寫十六進位 | `test_urlutils::test_unquote_to_bytes_hex_case` |
| UB-EP3 | %zz 非十六進位 | `test_urlutils::test_unquote_to_bytes_non_hex_kept` |
| UB-BV1 | '' 與 b'' | `test_urlutils::test_unquote_to_bytes_empty` |
| UB-BV2 | %00、%ff | `test_urlutils::test_unquote_to_bytes_byte_extremes` |
| UB-BV3 | 結尾 %、%4 | `test_urlutils::test_unquote_to_bytes_trailing_percent` |
| RS-EP1 | uses_netloc=True，有 port | `test_urlutils::test_register_scheme_with_netloc_and_port` |
| RS-EP2 | uses_netloc=False | `test_urlutils::test_register_scheme_without_netloc` |
| RS-EP3 | uses_netloc=False 且有 port | `test_urlutils::test_register_scheme_no_netloc_with_port_raises` |
| RS-EP4 | port 無法轉整數 | `test_urlutils::test_register_scheme_non_integer_port_raises` |
| RS-EP5 | uses_netloc 不是 True、False、None | `test_urlutils::test_register_scheme_bad_uses_netloc_raises` |
| RS-BV1 | default_port=0 與字串 '8080' | `test_urlutils::test_register_scheme_port_zero_and_string` |
| RS-BV2 | 同一 scheme 由 True 改成 False 再改回 | `test_urlutils::test_register_scheme_last_call_wins` |
| RS-BV3 | scheme 含大寫 | `test_urlutils::test_register_scheme_lowercases` |
| UT-EP1 | 完整 URL | `test_urlutils::test_to_text_roundtrip_full_url` |
| UT-EP2 | 不用 netloc 的 scheme：mailto: | `test_urlutils::test_to_text_no_netloc_scheme` |
| UT-EP3 | full_quote=True，非 ASCII 路徑 | `test_urlutils::test_to_text_full_quote_non_ascii_path` |
| UT-EP4 | 設定 fragment 後 | `test_urlutils::test_to_text_after_setting_fragment` |
| UT-BV1 | 空 URL | `test_urlutils::test_to_text_empty_url` |
| UT-BV2 | 沒有 path、path 為 / | `test_urlutils::test_to_text_no_path_vs_root_path` |
| UT-BV3 | 有 host，path 不以 / 開頭（手動設 path_parts） | `test_urlutils::test_to_text_adds_slash_for_relative_path_with_host` |
| GA-EP1 | 非預設 port | `test_urlutils::test_get_authority_non_default_port` |
| GA-EP2 | with_userinfo=True：只有 user、user 加 password | `test_urlutils::test_get_authority_with_userinfo` |
| GA-EP3 | IPv6 | `test_urlutils::test_get_authority_ipv6_brackets` |
| GA-EP4 | 國際化網域，full_quote 為 True 與 False | `test_urlutils::test_get_authority_idna` |
| GA-BV1 | port 等於預設（80）、差 1（81） | `test_urlutils::test_get_authority_default_port_boundary` |
| GA-BV2 | port 為 0 | `test_urlutils::test_get_authority_port_zero` |
| GA-BV3 | 沒有 host | `test_urlutils::test_get_authority_no_host` |
| DR-EP1 | step 為正整數天數，stop 在 start 之後 | `test_timeutils::test_daterange_positive_step_excludes_stop` |
| DR-EP2 | step 為負整數，stop 在 start 之前 | `test_timeutils::test_daterange_negative_step_excludes_stop` |
| DR-EP3 | step 為 timedelta | `test_timeutils::test_daterange_timedelta_step` |
| DR-EP4 | step 為 (年, 月, 日) tuple | `test_timeutils::test_daterange_tuple_step` |
| DR-EP5 | stop=None | `test_timeutils::test_daterange_stop_none_is_infinite` |
| DR-EP6 | start 不是 date | `test_timeutils::test_daterange_start_not_date_raises_type_error` |
| DR-EP7 | stop 不是 date 也不是 None | `test_timeutils::test_daterange_stop_not_date_raises_type_error` |
| DR-EP8 | step 不前進：0、(0, 1, -31) | `test_timeutils::test_daterange_non_advancing_step_raises_value_error` |
| DR-EP9 | step 方向與 stop 相反 | `test_timeutils::test_daterange_step_away_from_stop_is_empty` |
| DR-BV1 | stop 等於 start，inclusive 分別為 False、True | `test_timeutils::test_daterange_stop_equals_start` |
| DR-BV2 | stop 為 start 加 1 天，inclusive=False | `test_timeutils::test_daterange_stop_one_day_after_start_exclusive` |
| DR-BV3 | inclusive=True，step 剛好落在 stop | `test_timeutils::test_daterange_inclusive_step_lands_on_stop` |
| DR-BV4 | inclusive=True，step 沒有落在 stop（差 1 天） | `test_timeutils::test_daterange_inclusive_step_misses_stop_by_one_day` |
| DR-BV5 | 1/31 起，step=(0, 1, 0) | `test_timeutils::test_daterange_month_step_from_day_31_clamps_to_month_end` |
| DR-BV6 | 每日前進跨過 2/28：閏年與平年 | `test_timeutils::test_daterange_daily_across_feb_28_leap_and_common_year` |
| DR-BV7 | 以月前進跨過 12 月到 1 月 | `test_timeutils::test_daterange_monthly_across_december_increments_year` |
| IP-EP1 | 無時區的 isoformat() 字串 | `test_timeutils::test_isoparse_naive_roundtrip` |
| IP-EP2 | 結尾 Z | `test_timeutils::test_isoparse_z_suffix_is_utc` |
| IP-EP3 | +HH:MM 與 -HHMM | `test_timeutils::test_isoparse_numeric_offsets` |
| IP-EP4 | 非日期文字、空字串 | `test_timeutils::test_isoparse_invalid_text_raises_value_error` |
| IP-BV1 | 小數秒 3 位（.851）、6 位、1 位 | `test_timeutils::test_isoparse_fraction_digit_counts` |
| IP-BV2 | 小數秒 7 位以上 | `test_timeutils::test_isoparse_fraction_beyond_microseconds_truncated` |
| IP-BV3 | 時區 +00:00、+23:59、-23:59 | `test_timeutils::test_isoparse_timezone_offset_extremes` |
| IP-BV4 | 時區含秒 +05:30:15 | `test_timeutils::test_isoparse_timezone_offset_with_seconds` |
| IP-BV5 | 23:59:59 有效；24:00:00 的小時超出範圍 | `test_timeutils::test_isoparse_time_of_day_upper_boundary` |
| PT-EP1 | w、d、h、m、s 縮寫各一 | `test_timeutils::test_parse_timedelta_single_abbreviations`<br>`test_timeutils::test_parse_timedelta_combined_abbreviations` |
| PT-EP2 | 完整單字與空白：2 weeks 1 day | `test_timeutils::test_parse_timedelta_full_words_and_whitespace` |
| PT-EP3 | 帶小數：3.5m、.5h | `test_timeutils::test_parse_timedelta_decimal_values` |
| PT-EP4 | 負值：-1.5 weeks 3m 20s | `test_timeutils::test_parse_timedelta_negative_values` |
| PT-EP5 | 未知單位：5 years、3x | `test_timeutils::test_parse_timedelta_unknown_unit_raises` |
| PT-EP6 | 沒有數值或單位的文字：abc、5 | `test_timeutils::test_parse_timedelta_no_value_and_unit_raises` |
| PT-BV1 | 空字串、只有空白 | `test_timeutils::test_parse_timedelta_empty_and_whitespace_is_zero` |
| PT-BV2 | 0s、0.0d | `test_timeutils::test_parse_timedelta_zero_values` |
| PT-BV3 | 科學記號 1e3s | `test_timeutils::test_parse_timedelta_scientific_notation` |
| DT-EP1 | d 早於 other | `test_timeutils::test_decimal_relative_time_d_before_other_is_positive` |
| DT-EP2 | d 晚於 other | `test_timeutils::test_decimal_relative_time_d_after_other_is_negative` |
| DT-EP3 | cardinalize=False | `test_timeutils::test_decimal_relative_time_cardinalize_false_keeps_singular` |
| DT-EP4 | other=None，d 為 naïve 與 aware | `test_timeutils::test_decimal_relative_time_other_none_naive_uses_utc_now`<br>`test_timeutils::test_decimal_relative_time_other_none_aware_does_not_raise` |
| DT-BV1 | 差 0 秒 | `test_timeutils::test_decimal_relative_time_zero_difference` |
| DT-BV2 | 剛好 1 秒、1 小時、1 天的差 | `test_timeutils::test_decimal_relative_time_exactly_one_unit_is_singular` |
| DT-BV3 | ndigits=0 與 ndigits=1，差 900 天 | `test_timeutils::test_decimal_relative_time_ndigits_rounding` |
| DT-BV4 | 差 59 秒、60 秒、61 秒；59 分、60 分 | `test_timeutils::test_decimal_relative_time_unit_switch_points` |
| RT-EP1 | 過去時間 | `test_timeutils::test_relative_time_past_ends_with_ago` |
| RT-EP2 | 未來時間 | `test_timeutils::test_relative_time_future_ends_with_from_now_without_sign` |
| RT-BV1 | 差 0 秒 | `test_timeutils::test_relative_time_zero_difference` |
| RT-BV2 | 剛好 1 單位與 2 單位 | `test_timeutils::test_relative_time_singular_and_plural` |
| RT-BV3 | ndigits=1 時整數值 | `test_timeutils::test_relative_time_ndigits_integer_value_has_no_decimal_point` |
| TS-EP1 | naïve datetime | `test_timeutils::test_dt_to_timestamp_naive_is_utc` |
| TS-EP2 | aware datetime（非 UTC） | `test_timeutils::test_dt_to_timestamp_aware_non_utc_converted` |
| TS-EP3 | 有 tzinfo 但 utcoffset() 為 None | `test_timeutils::test_dt_to_timestamp_tzinfo_with_none_offset_treated_as_naive` |
| TS-BV1 | epoch 當下、前 1 秒、後 1 秒 | `test_timeutils::test_dt_to_timestamp_around_epoch` |
| TS-BV2 | 含 1 微秒 | `test_timeutils::test_dt_to_timestamp_keeps_microseconds` |
| SD-EP1 | 只有日期的格式 | `test_timeutils::test_strpdate_returns_date_not_datetime` |
| SD-EP2 | 含時間的格式 | `test_timeutils::test_strpdate_ignores_time_fields` |
| SD-EP3 | 字串與格式不符 | `test_timeutils::test_strpdate_mismatched_string_raises_value_error` |
| SD-BV1 | 2016-02-29 與 2015-02-29 | `test_timeutils::test_strpdate_leap_day_validity` |
| SD-BV2 | 23:59:59.999999 | `test_timeutils::test_strpdate_end_of_day_does_not_roll_over` |
| SG-EP1 | 規則變化 -s | `test_strutils::test_singularize_regular_s` |
| SG-EP2 | 子音加 ies | `test_strutils::test_singularize_consonant_ies` |
| SG-EP3 | -sses | `test_strutils::test_singularize_sses` |
| SG-EP4 | 不規則：feet | `test_strutils::test_singularize_irregular` |
| SG-EP5 | 已經是單數：glass、foot | `test_strutils::test_singularize_already_singular` |
| SG-EP6 | 大小寫：全小寫、全大寫、首字大寫 | `test_strutils::test_singularize_case_preserved` |
| SG-BV1 | 空字串、只有空白 | `test_strutils::test_singularize_empty_and_blank` |
| SG-BV2 | 母音加 ies 或 ys：monkeys | `test_strutils::test_singularize_vowel_ys` |
| PL-EP1 | 一般名詞 | `test_strutils::test_pluralize_regular` |
| PL-EP2 | 子音加 y | `test_strutils::test_pluralize_consonant_y` |
| PL-EP3 | 結尾 s、x、z、ch、sh | `test_strutils::test_pluralize_sibilant_endings` |
| PL-EP4 | 不規則：foot；單複同形：sheep | `test_strutils::test_pluralize_irregular_and_invariant` |
| PL-EP5 | 大小寫樣式 | `test_strutils::test_pluralize_case_preserved` |
| PL-BV1 | 空字串 | `test_strutils::test_pluralize_empty` |
| PL-BV2 | 母音加 y：day | `test_strutils::test_pluralize_vowel_y` |
| AC-EP1 | 沒有特殊字元 | `test_strutils::test_args2cmd_plain`<br>`test_strutils::test_args2cmd_matches_list2cmdline` |
| AC-EP2 | 含空白或 tab | `test_strutils::test_args2cmd_whitespace_quoted`<br>`test_strutils::test_args2cmd_matches_list2cmdline` |
| AC-EP3 | 含雙引號 | `test_strutils::test_args2cmd_double_quote_escaped`<br>`test_strutils::test_args2cmd_matches_list2cmdline` |
| AC-EP4 | 反斜線不在雙引號前 | `test_strutils::test_args2cmd_backslash_literal`<br>`test_strutils::test_args2cmd_matches_list2cmdline` |
| AC-BV1 | 空 list；含空字串的 list | `test_strutils::test_args2cmd_empty_cases`<br>`test_strutils::test_args2cmd_matches_list2cmdline` |
| AC-BV2 | 雙引號前有 1 個、2 個反斜線 | `test_strutils::test_args2cmd_backslashes_before_quote`<br>`test_strutils::test_args2cmd_matches_list2cmdline` |
| AC-BV3 | 需要引號且以反斜線結尾 | `test_strutils::test_args2cmd_trailing_backslash_when_quoted`<br>`test_strutils::test_args2cmd_matches_list2cmdline` |
| EL-EP1 | 文字較短 | `test_strutils::test_ellipsize_short_text_unchanged` |
| EL-EP2 | 文字較長且有空白 | `test_strutils::test_ellipsize_cut_at_space` |
| EL-EP3 | 截斷處有標點 | `test_strutils::test_ellipsize_strips_trailing_punctuation` |
| EL-EP4 | 單一長字 | `test_strutils::test_ellipsize_single_long_token_hard_cut` |
| EL-EP5 | 數字中的小數點 | `test_strutils::test_ellipsize_keeps_decimal_numbers_whole` |
| EL-EP6 | max_len 不大於省略號長度 | `test_strutils::test_ellipsize_invalid_max_len` |
| EL-BV1 | 長度等於 max_len、多 1 | `test_strutils::test_ellipsize_length_boundary` |
| EL-BV2 | max_len 為省略號長度加 1 | `test_strutils::test_ellipsize_minimum_max_len` |
| EL-BV3 | 空白剛好在上限位置 | `test_strutils::test_ellipsize_space_exactly_at_limit` |
| EL-BV4 | 任何結果 | `test_strutils::test_ellipsize_never_longer_than_max_len` |
| FI-EP1 | 不連續 | `test_strutils::test_format_int_list_non_contiguous` |
| FI-EP2 | 連續 | `test_strutils::test_format_int_list_contiguous` |
| FI-EP3 | 未排序、有重複 | `test_strutils::test_format_int_list_unsorted_and_duplicates` |
| FI-EP4 | 自訂 delim、range_delim、delim_space=True | `test_strutils::test_format_int_list_custom_delimiters` |
| FI-BV1 | 空 list、1 個元素 | `test_strutils::test_format_int_list_empty_and_single` |
| FI-BV2 | 連續 2 個（最短範圍）、相差 2 | `test_strutils::test_format_int_list_minimal_range_and_gap` |
| FI-BV3 | 範圍在結尾、單一值在結尾 | `test_strutils::test_format_int_list_last_item` |
| FI-BV4 | 重複值在範圍內與單一值後 | `test_strutils::test_format_int_list_duplicates_in_range_and_after_single` |
| CI-EP1 | 只有 range_string | `test_strutils::test_complement_int_list_basic` |
| CI-EP2 | 指定 range_start（含） | `test_strutils::test_complement_int_list_range_start` |
| CI-EP3 | 指定 range_end（不含） | `test_strutils::test_complement_int_list_range_end` |
| CI-EP4 | 自訂 delim、range_delim | `test_strutils::test_complement_int_list_custom_delimiters` |
| CI-BV1 | 空字串 | `test_strutils::test_complement_int_list_empty_string` |
| CI-BV2 | range_end 等於最大值、加 1、減 1 | `test_strutils::test_complement_int_list_range_end_around_max` |
| CI-BV3 | range_start 等於 range_end、相差 1 | `test_strutils::test_complement_int_list_start_equals_end` |
| CI-BV4 | range_end 為 0 或負數 | `test_strutils::test_complement_int_list_zero_or_negative_end` |
| MR-EP1 | dict 字串取代 | `test_strutils::test_multireplace_dict` |
| MR-EP2 | tuple 序列 | `test_strutils::test_multireplace_sequence_order_priority` |
| MR-EP3 | 預設 regex=False，字串含 regex 特殊字元 | `test_strutils::test_multireplace_default_is_literal` |
| MR-EP4 | regex=True | `test_strutils::test_multireplace_regex_true` |
| MR-EP5 | 已編譯且帶 IGNORECASE 的 pattern | `test_strutils::test_multireplace_compiled_pattern_flags_scoped` |
| MR-BV1 | 空 sub_map | `test_strutils::test_multireplace_empty_map` |
| MR-BV2 | 空文字 | `test_strutils::test_multireplace_empty_text` |
| MR-BV3 | 互換：a 換 b、b 換 a | `test_strutils::test_multireplace_swap_single_pass` |
| PI-EP1 | 單一數與範圍混合 | `test_strutils::test_parse_int_list_mixed` |
| PI-EP2 | 未排序 | `test_strutils::test_parse_int_list_sorted_output` |
| PI-EP3 | 自訂分隔 | `test_strutils::test_parse_int_list_custom_delimiters` |
| PI-EP4 | 非數字 | `test_strutils::test_parse_int_list_invalid` |
| PI-BV1 | 空字串、結尾多一個逗號 | `test_strutils::test_parse_int_list_empty_and_trailing_delim` |
| PI-BV2 | 範圍起訖相同 5-5 | `test_strutils::test_parse_int_list_same_endpoints` |
| PI-BV3 | 範圍反向 8-5 | `test_strutils::test_parse_int_list_reversed_range` |
| IR-EP1 | 混合 | `test_strutils::test_int_ranges_mixed` |
| IR-EP2 | 自訂分隔 | `test_strutils::test_int_ranges_custom_delimiters` |
| IR-BV1 | 空字串、單一數 | `test_strutils::test_int_ranges_empty_and_single` |
| IR-BV2 | 相鄰的範圍 1-2,3-4 | `test_strutils::test_int_ranges_adjacent_ranges_merge` |
| SL-EP1 | 標點與空白混合 | `test_strutils::test_slugify_punctuation_and_whitespace` |
| SL-EP2 | lower=False | `test_strutils::test_slugify_lower_false` |
| SL-EP3 | ascii=True | `test_strutils::test_slugify_ascii` |
| SL-EP4 | 自訂 delim | `test_strutils::test_slugify_custom_delim` |
| SL-BV1 | 空字串 | `test_strutils::test_slugify_empty` |
| SL-BV2 | 前後都是標點 | `test_strutils::test_slugify_leading_trailing_punctuation` |
| IS-EP1 | \n、\r、\r\n 各種行尾 | `test_strutils::test_iter_splitlines_common_endings` |
| IS-EP3 | 回傳型別 | `test_strutils::test_iter_splitlines_returns_iterator` |
| IS-BV1 | 空字串 | `test_strutils::test_iter_splitlines_empty` |
| IS-BV2 | 結尾有、沒有行尾 | `test_strutils::test_iter_splitlines_trailing_ending` |
| IS-BV3 | 連續兩個行尾 | `test_strutils::test_iter_splitlines_consecutive_endings` |
| UW-EP1 | 一段多行 | `test_strutils::test_unwrap_text_single_paragraph` |
| UW-EP2 | 多段 | `test_strutils::test_unwrap_text_multiple_paragraphs` |
| UW-EP3 | ending=None | `test_strutils::test_unwrap_text_ending_none` |
| UW-BV1 | 空字串 | `test_strutils::test_unwrap_text_empty` |
| UW-BV2 | 最後一段有、沒有結尾換行 | `test_strutils::test_unwrap_text_last_paragraph_kept` |
| UW-BV3 | 段落間多於一個空行 | 未載明，不測 |
| BH-EP1 | 各單位的一般值 | `test_strutils::test_bytes2human_units` |
| BH-EP2 | ndigits=2 | `test_strutils::test_bytes2human_ndigits` |
| BH-EP3 | 負數 | `test_strutils::test_bytes2human_negative` |
| BH-EP4 | inf、nan | `test_strutils::test_bytes2human_non_finite` |
| BH-BV1 | 0、1023、1024、1025 | `test_strutils::test_bytes2human_k_boundary` |
| BH-BV2 | 1024 的 2 次方減 1 | `test_strutils::test_bytes2human_rounds_up_to_next_unit` |
| BH-BV3 | 1024 的 8 次方與 9 次方 | `test_strutils::test_bytes2human_largest_unit` |
