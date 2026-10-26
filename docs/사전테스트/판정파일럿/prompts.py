"""행 목록 추출 지시문 (run_pilot.py와 src/run_virtual.py가 함께 씀. 글자를 바꾸면 API 캐시를 다시 쓰지 못함)"""

EXTRACT = ("You extract datasheet table rows for a design check. Use only the excerpts. Do NOT choose rows for any "
           "condition: for each parameter return EVERY row the excerpts give, with the conditions written on that row. "
           "If a parameter is not in the excerpts, return an empty list. Never guess or compute values.\n"
           "Each row has the fields below that apply plus \"page\" (from the excerpt header). Use null for an empty column; "
           "never move a typ value into max. Numbers only, no units. Units: V, A, °C, °C/W, mV, ns, kHz, %.\n"
           "Optional on any row: parts (part numbers the row applies to, only if the row names them), packages (package "
           "codes or names written on the row, only if the row names them).\n"
           "package_names: {code, name} for each package column of the thermal table (e.g. DBV, SOT-23).\n"
           "vin, vout: {min, max} from Recommended Operating Conditions, or from Features if not there.\n"
           "iout: {max, source} maximum output current; source \"roc\" (Recommended Operating Conditions) or \"features\". "
           "Not the current limit.\n"
           "ta: {max} ambient temperature from Recommended Operating Conditions. tj: {max} operating junction temperature "
           "(not the absolute maximum rating).\n"
           "rtheta_ja: {packages, board, typ} junction-to-ambient thermal resistance for every package column; board "
           "\"JEDEC\" or \"EVM\" (JEDEC if the table has no board split).\n"
           "vdo: {packages, iout_A, vout_min, vout_max, tj_max_C, typ, max} every dropout voltage row, values in mV, iout_A in "
           "A; vout_min/vout_max the output voltage range of the row (null if none); tj_max_C the upper end of the row's "
           "junction temperature range (85 or 125), null if the rows are not split by temperature.\n"
           "ton_min: {typ, max} minimum controllable on time, ns. fsw: {min, typ, max} switching frequency, kHz. "
           "dmax: {min, typ} maximum duty ratio, %.\n"
           "Return JSON only: {parameter: [rows], ...}")
# 단위 칸 구성: 숫자는 표에 적힌 그대로, 단위는 unit 칸에 (변환은 코드가 함)
EXTRACT_UNIT = (EXTRACT
                .replace("Numbers only, no units. Units: V, A, °C, °C/W, mV, ns, kHz, %.",
                         "Write numbers exactly as printed in the table (do not convert units) and put the printed unit "
                         "in \"unit\" on every row (e.g. mA, A, V, mV, ns, kHz, °C, °C/W, %). The condition field iout_A "
                         "is always in A.")
                .replace("every dropout voltage row, values in mV, iout_A in A;", "every dropout voltage row;")
                .replace("minimum controllable on time, ns.", "minimum controllable on time.")
                .replace("switching frequency, kHz.", "switching frequency."))
assert EXTRACT_UNIT.count("as printed") == 1 and "values in mV" not in EXTRACT_UNIT
TAG_NOTE = ("\nIn the excerpts, table numbers carry their column in brackets, e.g. 250[MAX] or 105[TYP]. "
            "Put each number in the column its tag names.")
# 열 정보 표 패키지 열 표시 (src/run_virtual.py의 pkg 구성)
PKG_NOTE = ("\nIn the thermal table, numbers carry their package column instead, e.g. 193.4[DBV]. Use that package for "
            "the row; a package whose cell is empty or N/A has no row.")
# 드롭아웃 표 블록 (src/run_virtual.py의 vdo 구성)
VDO_NOTE = ("\nDropout tables are often split into blocks by junction temperature range (e.g. -40°C to 85°C and "
            "-40°C to 125°C), each repeating the output voltage rows. Return the rows of every block, with tj_max_C set "
            "from the block's range.")
