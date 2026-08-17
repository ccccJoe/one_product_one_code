# coding: utf-8
# author: lsy
import datetime
import json
import time
import traceback
import uuid

import requests
import pymysql
from loguru import logger

from notify_email import send_result_email

env = 'prod'

if env == 'prod':
    HOST = '10.216.3.37'
    PORT = 19923
    USERNAME = 'store_admin'
    PASSWORD = '7qutwF$voFcLVyPg'
    DB = "activity_exec_report"
    SOURCE_HOST = '10.216.3.62'
    SOURCE_PORT = 19923
    SOURCE_USERNAME = 'store_admin'
    SOURCE_PASSWORD = '7qutwF$voFcLVyPg'
    SOURCE_DB = 'activity_management'
    CALENDAR_URL = 'https://apim.marschina.com/zuul/store-sops/mars/calendar'

elif env == 'qa':
    HOST = '10.216.3.94'
    PORT = 19923
    USERNAME = 'inkstone'
    PASSWORD = 'Inkstone@666'
    DB = 'activity_exec_report'
    SOURCE_HOST = '10.216.3.63'
    SOURCE_PORT = 19923
    SOURCE_USERNAME = 'inkstone'
    SOURCE_PASSWORD = 'Inkstone@666'
    SOURCE_DB = 'activity_management'
    CALENDAR_URL = 'https://apim-qa.marschina.com/zuul/store-sops/mars/calendar'

else:
    HOST = '192.168.50.105'
    PORT = 3306
    USERNAME = 'inkstone'
    PASSWORD = 'Inkstone@666'
    DB = 'activity_management'
    SOURCE_HOST = '192.168.50.105'
    SOURCE_PORT = 3306
    SOURCE_USERNAME = 'inkstone'
    SOURCE_PASSWORD = 'Inkstone@666'
    SOURCE_DB = 'activity_management'
    CALENDAR_URL = 'https://apim-qa.marschina.com/zuul/store-sops/mars/calendar'

STORE_QUERY_HEADERS = {'X-USERNAME': 'TESTDA', 'Content-Type': 'application/json'}


con1 = pymysql.connect(host=HOST, port=PORT, user=USERNAME, password=PASSWORD, db=DB, charset="utf8")
cursor = con1.cursor()

# 源库连接（qa/prod 与目标库不同，dev 相同）
source_con = pymysql.connect(host=SOURCE_HOST, port=SOURCE_PORT, user=SOURCE_USERNAME, password=SOURCE_PASSWORD, db=SOURCE_DB, charset="utf8")
source_cursor = source_con.cursor()

UUID = uuid.uuid1()
TASK_ID = 29  # TODO: 部署时替换为本算子实际分配的任务 ID（与其他算子区分）


CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS activity_exec_by_store (
    id                          BIGINT AUTO_INCREMENT PRIMARY KEY,
    report_generate_date        DATE            COMMENT '任务执行日期',
    data_date                   DATE            COMMENT '数据日期',
    report_date                 DATE            COMMENT '门店最后回传日',
    period                      VARCHAR(64)     COMMENT 'P',
    mars_date                   VARCHAR(64)     COMMENT '玛氏日期',
    activity_id                 VARCHAR(64)     COMMENT '活动ID',
    store_code                  VARCHAR(64)     COMMENT '门店编码',
    ext_store_code              VARCHAR(64)     COMMENT '第三方门店编码',
    is_mars_store               VARCHAR(64)     COMMENT '是否玛氏门店',
    store_name                  VARCHAR(255)    COMMENT '门店名称',
    province_name               VARCHAR(64)     COMMENT '国家省名称',
    city_name                   VARCHAR(64)     COMMENT '国家市名称',
    region_name                 VARCHAR(64)     COMMENT '国家区县名称',
    mars_region_name            VARCHAR(64)     COMMENT '玛氏大区',
    mars_province_name          VARCHAR(64)     COMMENT '玛氏省份',
    mars_city_cluster_name      VARCHAR(64)     COMMENT '玛氏城市群',
    mars_city_name              VARCHAR(64)     COMMENT '玛氏城市',
    mars_region_name_current    VARCHAR(64)     COMMENT '玛氏大区_当前',
    mars_province_name_current  VARCHAR(64)     COMMENT '玛氏省份_当前',
    mars_city_cluster_name_current VARCHAR(64)  COMMENT '玛氏城市群_当前',
    mars_city_name_current      VARCHAR(64)     COMMENT '玛氏地级市_当前',
    rtm_channel_name            VARCHAR(64)     COMMENT 'RTM渠道名称',
    channel_name                VARCHAR(64)     COMMENT '一级渠道名称',
    channel_level2_name         VARCHAR(64)     COMMENT '二级渠道名称',
    store_channel_name          VARCHAR(64)     COMMENT '三级渠道名称',
    yield_grade                 VARCHAR(64)     COMMENT '产量等级',
    supervisor_code             VARCHAR(512)    COMMENT '上级主管编码',
    supervisor_name             VARCHAR(512)    COMMENT '上级主管',
    store_manager_code          VARCHAR(64)     COMMENT '门店负责人工号',
    store_manager_name          VARCHAR(64)     COMMENT '门店负责人名称',
    first_store_manager_code    VARCHAR(64)     COMMENT '首次匹配的门店负责人工号',
    first_store_manager_name    VARCHAR(64)     COMMENT '首次匹配的门店负责人名称',
    cal_cover_mode              VARCHAR(64)     COMMENT '玛氏覆盖模式',
    state                       VARCHAR(64)     COMMENT '门店状态',
    verify_source               VARCHAR(64)     COMMENT '门店认证来源',
    gaode_poi_id                VARCHAR(64)     COMMENT '高德POI ID',
    longitude                   VARCHAR(32)     COMMENT '经度',
    latitude                    VARCHAR(32)     COMMENT '纬度',
    store_addr                  VARCHAR(255)    COMMENT '门店地址',
    wwy_customer_code1          VARCHAR(64)     COMMENT '箭牌供货商编码1',
    wwy_customer_name1          VARCHAR(64)     COMMENT '箭牌供货商名称1',
    cho_customer_code1          VARCHAR(64)     COMMENT '巧克力供货商编码1',
    cho_customer_name1          VARCHAR(64)     COMMENT '巧克力供货商名称1',
    chips_customer_code1        VARCHAR(64)     COMMENT '薯片供货商编码1',
    chips_customer_name1        VARCHAR(64)     COMMENT '薯片供货商名称1',
    cereal_customer_code1       VARCHAR(64)     COMMENT '谷物供货商编码1',
    cereal_customer_name1       VARCHAR(64)     COMMENT '谷物供货商名称1',
    first_reg_date              DATE            COMMENT '门店首次注册日期',
    signup_date                 DATE            COMMENT '活动报名日期',
    first_scan_date             DATE            COMMENT '首瓶扫码日期',
    first_ref_date              DATE            COMMENT '首次推荐日期',
    scan_bottles                INT             COMMENT '门店扫码瓶数',
    scan_reward                 DECIMAL(10,2)   COMMENT '门店扫码奖励-元',
    ref_bottles                 INT             COMMENT '门店推荐瓶数',
    ref_reward                  DECIMAL(10,2)   COMMENT '门店推荐奖励-元',
    has_real_store              INT             COMMENT '是否有实名门店（上传身份证）',
    withdraw_amount             DECIMAL(10,2)   COMMENT '提现-元',
    avg_daily_ref               DECIMAL(10,4)   COMMENT '日均推荐',
    date_diff                   INT             COMMENT '日期差值',
    is_registered               INT            COMMENT '是否门店注册',
    is_first_scan               INT            COMMENT '是否完成扫首瓶',
    has_first_ref               INT            COMMENT '是否有推荐-首次',
    has_signup                  INT            COMMENT '是否有报名活动',
    is_first_subsidy            INT            COMMENT '是否首次货补',
    subsidy_bottles             INT            COMMENT '货补瓶数（店主给消费者）',
    repl_bottles                INT            COMMENT '已补货瓶数（经销商给门店）',
    ikste_create_timestamp                 DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '数据插入时间',
    KEY idx_dedup_key (activity_id, report_date, store_code),
    KEY idx_report_generate_date (report_generate_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""

# 不需要加工的字段：直接从数据源同名字段读取（period/mars_date 改为按 data_date 调接口获取）
DIRECT_FIELDS = [
    'report_date', 'activity_id', 'store_code',
    'ext_store_code', 'is_mars_store', 'store_name', 'province_name', 'city_name',
    'region_name', 'mars_region_name', 'mars_province_name', 'mars_city_cluster_name',
    'mars_city_name', 'mars_region_name_current', 'mars_province_name_current',
    'mars_city_cluster_name_current', 'mars_city_name_current', 'rtm_channel_name',
    'channel_name', 'channel_level2_name', 'store_channel_name', 'yield_grade',
    'supervisor_code', 'supervisor_name', 'store_manager_code', 'store_manager_name',
    'first_store_manager_code', 'first_store_manager_name',
    'cal_cover_mode', 'state', 'verify_source', 'gaode_poi_id', 'longitude',
    'latitude', 'store_addr', 'wwy_customer_code1', 'wwy_customer_name1',
    'cho_customer_code1', 'cho_customer_name1', 'chips_customer_code1',
    'chips_customer_name1', 'cereal_customer_code1', 'cereal_customer_name1',
]

# 字段读取来源映射：目标字段 -> 源表实际读取的列名（仅当与目标字段名不同时配置）
# 4 个 _current 字段取源表的非 current 同名列
SOURCE_COL_MAP = {
    'mars_region_name_current':       'mars_region_name',
    'mars_province_name_current':     'mars_province_name',
    'mars_city_cluster_name_current': 'mars_city_cluster_name',
    'mars_city_name_current':         'mars_city_name',
}

# 数值/标志字段：同样取最后一条（avg_daily_ref 的分子 ref_bottles 即来自这里）
NUMERIC_FIELDS = [
    'scan_bottles', 'scan_reward', 'ref_bottles', 'ref_reward',
    'has_real_store', 'withdraw_amount', 'is_registered', 'is_first_scan',
    'has_first_ref', 'has_signup', 'is_first_subsidy', 'subsidy_bottles', 'repl_bottles',
]

# 日期字段：去重时取最小日期（本批次内累计取 min，None 忽略，不查插入前的历史数据）
MIN_DATE_FIELDS = ['first_reg_date', 'signup_date', 'first_scan_date', 'first_ref_date']

# 0/1 标志字段：去重时做逻辑 OR（本批次内同键任一条为1则为1，否则取最新值），不查历史数据
OR_FLAG_FIELDS = [
    'is_registered', 'has_real_store', 'is_first_scan',
    'has_first_ref', 'has_signup', 'is_first_subsidy',
]

# 累计字段：按 activity_id+store_code 从所有源表累计到统计日期（report_date<=D）的 SUM
SUM_FIELDS = [
    'scan_bottles', 'scan_reward', 'ref_bottles', 'ref_reward',
    'withdraw_amount', 'subsidy_bottles', 'repl_bottles',
]

# 计算字段：去重完成后基于合并结果计算
COMPUTED_FIELDS = ['date_diff', 'avg_daily_ref']

# 从源表读取的字段（顺序即 dedup_map 中每行的值顺序）
SOURCE_FIELDS = DIRECT_FIELDS + NUMERIC_FIELDS + MIN_DATE_FIELDS
# 最终写入表的字段：源表字段 + 计算字段 + 任务执行日期 + 数据日期 + 接口字段(period/mars_date)
# 后四个对整批执行取值相同（report_generate_date / data_date / period / mars_date），在行尾统一追加
INSERT_FIELDS = SOURCE_FIELDS + COMPUTED_FIELDS + ['report_generate_date', 'data_date', 'period', 'mars_date']

FIELD_IDX = {f: i for i, f in enumerate(SOURCE_FIELDS)}
MIN_DATE_IDX = {FIELD_IDX[f] for f in MIN_DATE_FIELDS}
OR_FLAG_IDX = {FIELD_IDX[f] for f in OR_FLAG_FIELDS}

# 唯一标识：活动id + 门店编码。本批次内据此去重，
# 同一键的不同记录：report_date 取最大，MIN_DATE_FIELDS 取最小，0/1标志做OR，其余取最后一条
DEDUP_KEY_FIELDS = ('activity_id', 'store_code')
DEDUP_KEY_IDX = [FIELD_IDX[f] for f in DEDUP_KEY_FIELDS]
REPORT_DATE_IDX = FIELD_IDX['report_date']


def get_source_tables():
    """获取源库中所有以 activity_data_ 开头的表名"""
    source_cursor.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema = %s AND table_name LIKE 'activity\\_data\\_%%'",
        (SOURCE_DB,)
    )
    return [row[0] for row in source_cursor.fetchall()]


_table_columns_cache = {}

def get_table_columns(table_name):
    """获取源表的列名集合（一次任务内表结构不变，缓存避免重复查 information_schema）"""
    if table_name in _table_columns_cache:
        return _table_columns_cache[table_name]
    source_cursor.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema = %s AND table_name = %s",
        (SOURCE_DB, table_name),
    )
    cols = {row[0] for row in source_cursor.fetchall()}
    _table_columns_cache[table_name] = cols
    return cols


def _to_date(val):
    """将日期值统一转为 date 以便比较；无法解析返回 None"""
    if val is None or val == '':
        return None
    if isinstance(val, datetime.datetime):
        return val.date()
    if isinstance(val, datetime.date):
        return val
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.datetime.strptime(str(val), fmt).date()
        except ValueError:
            continue
    return None




def _merge_row(old, new):
    """同一唯一键的两条记录合并：report_date 取最大，MIN_DATE_FIELDS 取最小，0/1标志做OR，其余取后一条(new)"""
    merged = list(new)
    # report_date 取最大
    old_rd, new_rd = _to_date(old[REPORT_DATE_IDX]), _to_date(new[REPORT_DATE_IDX])
    if old_rd is not None and new_rd is not None:
        merged[REPORT_DATE_IDX] = old[REPORT_DATE_IDX] if old_rd >= new_rd else new[REPORT_DATE_IDX]
    elif old_rd is not None:
        merged[REPORT_DATE_IDX] = old[REPORT_DATE_IDX]
    # MIN_DATE_FIELDS 取最小
    for i in MIN_DATE_IDX:
        old_d, new_d = _to_date(old[i]), _to_date(new[i])
        if old_d is None:
            merged[i] = new[i]
        elif new_d is None:
            merged[i] = old[i]
        else:
            merged[i] = old[i] if old_d <= new_d else new[i]
    for i in OR_FLAG_IDX:
        merged[i] = 1 if (old[i] == 1 or new[i] == 1) else new[i]
    return merged


def _compute_fields(row):
    """基于合并后的行计算 date_diff 与 avg_daily_ref，返回 (date_diff, avg_daily_ref)

    date_diff = 统计日期 - 首瓶扫码日期 + 1（含当天）；首瓶扫码日期为空时为 None
    avg_daily_ref = 门店推荐瓶数(ref_bottles) / date_diff；date_diff 为空时为 None
    """
    report_d = _to_date(row[FIELD_IDX['report_date']])
    scan_d = _to_date(row[FIELD_IDX['first_scan_date']])
    if report_d is None or scan_d is None:
        return None, None

    date_diff = (report_d - scan_d).days + 1  # 含当天
    if date_diff <= 0:
        # 首瓶扫码日期晚于统计日期，属异常数据，无法计算
        return None, None

    ref_bottles = row[FIELD_IDX['ref_bottles']]
    if ref_bottles is None:
        avg_daily_ref = None
    else:
        avg_daily_ref = round(float(ref_bottles) / date_diff, 4)
    return date_diff, avg_daily_ref


def query_calendar(data_date):
    """按数据日期查玛氏日历接口，返回 (period, mars_date)；失败返回 (None, None)

    同一次执行 data_date 固定，只需调用一次。
    mars_date 由接口返回的 week 与 mars_day 拼成 "{week}D{mars_day末位}"
    """
    try:
        resp = requests.get(CALENDAR_URL, params={'date': data_date}, headers=STORE_QUERY_HEADERS, timeout=10)
        body = resp.json()
        obj = body.get('object', {}) if resp.status_code == 200 and body.get('is_success') else {}
    except Exception:
        logger.error(traceback.format_exc())
        obj = {}
    period = obj.get('period')
    week = obj.get('week', '')
    mars_day = obj.get('mars_day', '')
    mars_date = f"{week}D{mars_day[-1]}" if week and mars_day else None
    return period, mars_date


def fetch_history_aggregates(store_codes):
    """按 store_code 批量查询 activity_exec_by_store 历史记录的聚合值

    日期字段取 MIN（跨所有活动、所有 report_date 的历史最小日期）；0/1 标志字段取 MAX（OR）
    store_codes: [store_code, ...]
    返回: {store_code: {'dates': {date_field: min_date}, 'flags': {flag_field: max_int}}}
    """
    result = {}
    if not store_codes:
        return result

    date_cols = ", ".join(f"MIN(`{f}`) AS `{f}`" for f in MIN_DATE_FIELDS)
    flag_cols = ", ".join(f"MAX(`{f}`) AS `{f}`" for f in OR_FLAG_FIELDS)
    agg_cols = f"{date_cols}, {flag_cols}"
    n_date = len(MIN_DATE_FIELDS)
    batch = 500
    key_list = list(store_codes)
    for start in range(0, len(key_list), batch):
        chunk = key_list[start:start + batch]
        cond = ", ".join(["%s"] * len(chunk))
        cursor.execute(
            f"SELECT store_code, {agg_cols} "
            f"FROM activity_exec_by_store WHERE store_code IN ({cond}) "
            f"GROUP BY store_code",
            chunk,
        )
        for r in cursor.fetchall():
            dates = {MIN_DATE_FIELDS[j]: _to_date(r[1 + j]) for j in range(n_date)}
            flags = {OR_FLAG_FIELDS[j]: r[1 + n_date + j] for j in range(len(OR_FLAG_FIELDS))}
            result[r[0]] = {'dates': dates, 'flags': flags}
    return result


def fetch_sum_fields(source_tables, dedup_keys, cutoff_date=None):
    """从所有源表累计 SUM_FIELDS，按 (activity_id, store_code) 全量累计

    cutoff_date: 传入时只累计 report_date < cutoff_date 的数据；None 时全量
    dedup_keys: [(activity_id, store_code), ...]
    """
    if not source_tables or not dedup_keys:
        return {}

    # 只保留本批次涉及的 (activity_id, store_code)，过滤无关聚合结果
    wanted = set(dedup_keys)
    # 累加器：(aid, sc) -> {field: total}，初始 0，跨多张源表累加
    acc = {}
    for t in source_tables:
        src_cols = get_table_columns(t)
        if not {'activity_id', 'store_code'}.issubset(src_cols):
            continue
        # 列存在则在库内 SUM 聚合，不存在则取 NULL（避免 SQL 报错）
        cols = ", ".join(
            f"SUM(`{f}`) AS `{f}`" if f in src_cols else f"NULL AS `{f}`" for f in SUM_FIELDS
        )
        if cutoff_date is not None and 'report_date' in src_cols:
            source_cursor.execute(
                f"SELECT activity_id, store_code, {cols} FROM `{t}` "
                f"WHERE report_date<%s GROUP BY activity_id, store_code",
                (cutoff_date,),
            )
        else:
            source_cursor.execute(
                f"SELECT activity_id, store_code, {cols} FROM `{t}` "
                f"GROUP BY activity_id, store_code"
            )
        for r in source_cursor.fetchall():
            key = (r[0], r[1])
            if key not in wanted:
                continue
            slot = acc.setdefault(key, {f: 0 for f in SUM_FIELDS})
            for j, f in enumerate(SUM_FIELDS):
                v = r[2 + j]
                if v is not None:
                    slot[f] += v
    return acc


def process_table(table_name, dedup_map, logger, cutoff_date=None):
    """从单张源表读取字段，按唯一键填入 dedup_map（日期取最小，其余取最后一条）

    cutoff_date: 若传入，则只取 report_date < cutoff_date 的数据；None 则全量
    """
    src_cols = get_table_columns(table_name)

    def _col_expr(field):
        src = SOURCE_COL_MAP.get(field, field)
        return f"`{src}` AS `{field}`" if src in src_cols else f"NULL AS `{field}`"

    select_expr = ", ".join(_col_expr(col) for col in SOURCE_FIELDS)
    if cutoff_date is not None and 'report_date' in src_cols:
        source_cursor.execute(
            f"SELECT {select_expr} FROM `{table_name}` WHERE `report_date` < %s",
            (cutoff_date,),
        )
    else:
        source_cursor.execute(f"SELECT {select_expr} FROM `{table_name}`")
    rows = source_cursor.fetchall()
    if not rows:
        logger.info(f"{table_name} 无数据，跳过")
        return 0

    for row in rows:
        key = tuple(row[i] for i in DEDUP_KEY_IDX)
        if key in dedup_map:
            dedup_map[key] = _merge_row(dedup_map[key], row)
        else:
            dedup_map[key] = list(row)
    logger.info(f"{table_name} 读取 {len(rows)} 条")
    return len(rows)


def init_task_record():
    """初始化 task_record 任务记录表，不存在则建表并插入本任务初始行"""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS `task_record` (
            `id`                     INT PRIMARY KEY,
            `last_update_time`       DATETIME,
            `progress`               TEXT,
            `last_task_instance_uid` VARCHAR(64),
            `status`                 INT DEFAULT 1
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)
    con1.commit()

    cursor.execute("SELECT COUNT(*) FROM `task_record` WHERE `id` = %s", (TASK_ID,))
    if cursor.fetchone()[0] == 0:
        cursor.execute(
            "INSERT INTO `task_record` (`id`, `last_update_time`, `progress`, `last_task_instance_uid`, `status`)"
            " VALUES (%s, %s, %s, %s, %s)",
            (TASK_ID, datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), '{}', str(UUID), 1)
        )
        con1.commit()


def check():
    """读取本任务的进度数据与状态：返回 (progress_dict, status)"""
    cursor.execute("SELECT * FROM `task_record` WHERE `id` = %s", (TASK_ID,))
    row = cursor.fetchone()
    return json.loads(row[2]), row[4]


def record_task():
    """标记任务进入运行中（status=0）"""
    try:
        cursor.execute(
            "UPDATE `task_record` SET `last_update_time`=%s, `last_task_instance_uid`=%s, `status`=0 WHERE `id`=%s",
            (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), str(UUID), TASK_ID)
        )
        con1.commit()
    except Exception:
        logger.error(traceback.format_exc())
        con1.rollback()


def end(data, status):
    """任务结束，回写进度与最终状态（status=1 成功 / -1 失败）"""
    try:
        cursor.execute(
            "UPDATE `task_record` SET `last_update_time`=%s, `last_task_instance_uid`=%s, `status`=%s, `progress`=%s WHERE `id`=%s",
            (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), str(UUID), status, json.dumps(data, ensure_ascii=False), TASK_ID)
        )
        con1.commit()
    except Exception:
        logger.error(traceback.format_exc())
        con1.rollback()


def _table_name_from_create_sql(sql):
    """从 CREATE TABLE IF NOT EXISTS <name> ( ... 中解析表名"""
    after = sql.split("IF NOT EXISTS", 1)[1].strip()
    return after.split("(", 1)[0].strip().split()[0]


def _column_defs_from_create_sql(sql):
    """返回 [(列名, 该列完整定义), ...]，跳过主键/索引/约束等非列定义行"""
    body = sql[sql.index("(") + 1: sql.rindex(")")]
    skip = ('PRIMARY', 'KEY', 'UNIQUE', 'INDEX', 'CONSTRAINT', 'FOREIGN', 'CHECK')
    defs = []
    for line in body.splitlines():
        line = line.strip().rstrip(",").strip()
        if not line:
            continue
        first = line.split()[0]
        if first.upper() in skip:
            continue
        defs.append((first.strip("`"), line))
    return defs


def sync_table_columns(logger):
    """对比 CREATE_TABLE_SQL 与实际表结构，补齐缺失的列（仅新增，不改/删）

    解决「向 CREATE_TABLE_SQL 加了新列，但表已存在、IF NOT EXISTS 不补列」导致的 Unknown column。
    """
    table = _table_name_from_create_sql(CREATE_TABLE_SQL)
    cursor.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema = DATABASE() AND table_name = %s",
        (table,),
    )
    existing = {row[0].lower() for row in cursor.fetchall()}
    prev = None  # 记录上一列名，新增列按 CREATE 中的顺序插到它后面
    for col, col_def in _column_defs_from_create_sql(CREATE_TABLE_SQL):
        if col.lower() in existing:
            prev = col
            continue
        pos = f"AFTER `{prev}`" if prev else "FIRST"
        cursor.execute(f"ALTER TABLE `{table}` ADD COLUMN {col_def} {pos}")
        logger.info(f"表 {table} 补充缺失列: {col}")
        prev = col
    con1.commit()


def main(logger, report_generate_date=None):
    # 若不存在则创建 activity_exec_by_store 表
    cursor.execute(CREATE_TABLE_SQL)
    con1.commit()
    # 表已存在但缺新列时，自动补齐（避免每次加字段都要手动删表）
    sync_table_columns(logger)
    logger.info("activity_exec_by_store 表已就绪")

    # 初始化任务记录，读取上次状态
    init_task_record()
    _, status = check()

    # 发现所有 activity_data_ 开头的源表
    tables = get_source_tables()
    logger.info(f"共发现 {len(tables)} 张源表: {tables}")

    if status == 1:
        logger.info("执行新的任务：code: 1")
    elif status == 0:
        logger.info("任务运行中：code: 0")
    else:
        logger.info(f"执行上一次失败的任务：code: {status}")
    record_task()

    # 入参传入指定日期时：作为取数截止日(cutoff)，只算源表 report_date < 该日期 的快照；
    # 不传时：cutoff=None 表示全量读取，report_generate_date 取今天（保持每日调度现状）
    cutoff_date = report_generate_date
    if report_generate_date is None:
        report_generate_date = datetime.date.today()
    logger.info(f"本次任务执行日期 report_generate_date = {report_generate_date}，取数截止日 cutoff = {cutoff_date or '全量'}")

    # 数据日期 = 任务执行日期 - 1 天；period / mars_date 按 data_date 调一次日历接口（整批一致）
    data_date = report_generate_date - datetime.timedelta(days=1)
    period, mars_date = query_calendar(data_date.strftime("%Y-%m-%d"))
    logger.info(f"数据日期 data_date = {data_date}，period = {period}，mars_date = {mars_date}")

    # 进度信息，写入 task_record.progress 便于日后排查
    progress = {
        'run_uid': str(UUID),
        'start_time': datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        'source_tables': tables,
        'table_rows': {},
        'read_rows': 0,
    }
    current_table = None
    try:
        # 先读取所有源表，按唯一键(活动id+统计日期+门店编码)在本批次内去重
        dedup_map = {}
        for t in tables:
            current_table = t
            cnt = process_table(t, dedup_map, logger, cutoff_date)
            progress['table_rows'][t] = cnt
            progress['read_rows'] += cnt

        # 查询数据库历史同 key 记录的聚合值：日期取最小、标志取OR（均不改历史行）
        hist_keys = set(dedup_map.keys())  # {(activity_id, store_code)}
        # 日期/标志聚合按 store_code 跨所有活动和 report_date 取历史最小/最大
        hist_agg = fetch_history_aggregates({k[1] for k in hist_keys})

        # 从源表累计 SUM_FIELDS
        sum_map = fetch_sum_fields(tables, list(hist_keys), cutoff_date)

        # 去重后逐行：日期取 min(批次内, 历史)、标志 OR 历史、累计字段取源表 SUM，再计算 date_diff / avg_daily_ref
        rows = []
        for key, merged in dedup_map.items():
            sc = key[1]
            h = hist_agg.get(sc)
            # 日期字段：与历史最小日期取更小者
            for f in MIN_DATE_FIELDS:
                idx = FIELD_IDX[f]
                if h:
                    hist_d = h['dates'].get(f)
                    batch_d = _to_date(merged[idx])
                    if hist_d is not None and (batch_d is None or hist_d < batch_d):
                        merged[idx] = hist_d
            if h:
                # 0/1 标志字段：历史曾为 1 则新行直接为 1
                for f in OR_FLAG_FIELDS:
                    if h['flags'].get(f) == 1:
                        merged[FIELD_IDX[f]] = 1
            # 累计字段：用源表 SUM 覆盖本批次值
            s = sum_map.get(key)
            if s:
                for f in SUM_FIELDS:
                    merged[FIELD_IDX[f]] = s[f]
            date_diff, avg_daily_ref = _compute_fields(merged)
            rows.append(tuple(merged) + (date_diff, avg_daily_ref, report_generate_date, data_date, period, mars_date))

        # 前置计算（读源表+聚合）耗时较长，目标库连接 con1 可能已空闲超时被断开，写入前先重连
        con1.ping(reconnect=True)

        # 幂等重跑：写入前先清掉本次执行日期(report_generate_date)已存在的数据，避免重复执行产生当天重复行。
        # 仅删当天(本次执行日期)的数据，不影响其它日期的历史；与下方 INSERT 同属一个事务，失败整体回滚。
        cursor.execute(
            "DELETE FROM activity_exec_by_store WHERE report_generate_date = %s",
            (report_generate_date,),
        )
        deleted = cursor.rowcount
        if deleted:
            logger.info(f"清理本次执行日期({report_generate_date})已存在数据 {deleted} 条后重新写入")

        if rows:
            cols_sql = ", ".join(f"`{c}`" for c in INSERT_FIELDS)
            placeholders = ", ".join(["%s"] * len(INSERT_FIELDS))
            insert_sql = f"INSERT INTO activity_exec_by_store ({cols_sql}) VALUES ({placeholders})"
            cursor.executemany(insert_sql, rows)

        con1.commit()
        progress['inserted_rows'] = len(rows)
        progress['finish_time'] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        end(progress, 1)
        logger.info(f"全部完成，读取 {progress['read_rows']} 条，去重后写入 {len(rows)} 条")
        return {"status": "success", "tables": tables, "read_rows": progress['read_rows'], "rows": len(rows)}
    except Exception as e:
        logger.error(traceback.format_exc())
        con1.rollback()
        progress['failed_table'] = current_table
        progress['error'] = str(e)
        progress['fail_time'] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        end(progress, -1)
        raise

def execute(input_parameters, hyperparameters, tid, running_environment, logger):
    try:
        # 从 req_params.date 解析指定重跑日期（不传则用今天）
        report_generate_date = None
        try:
            if isinstance(input_parameters, str):
                input_parameters = json.loads(input_parameters)
            req_params = input_parameters.get('req_params', {})
            # req_params 可能是嵌套的 JSON 字符串，需要再解析一次
            if isinstance(req_params, str):
                req_params = json.loads(req_params)
            date_val = req_params.get('date')
            # date 可能是数组（如 ["2026-06-10"]），取第一个元素
            if isinstance(date_val, list) and date_val:
                date_str = date_val[0]
            else:
                date_str = date_val
            if date_str:
                report_generate_date = datetime.datetime.strptime(date_str, '%Y-%m-%d').date()
                logger.info(f"解析成功 report_generate_date: {report_generate_date}")
        except Exception as e:
            logger.error(f"解析 date 参数失败: {e}", exc_info=True)
        result = main(logger, report_generate_date)
        # 执行成功：发送成功结果邮件（发信失败不影响主流程）
        send_result_email(
            env, True,
            f"任务执行成功。\n"
            f"读取源数据: {result.get('read_rows')} 条\n"
            f"处理后写入: {result.get('rows')} 条\n"
            f"Mysql数据源表:\n" + "\n".join(f"  - {t}" for t in result.get('tables', []))
        )
        return result
    except Exception as e:
        logger.info(repr(e))
        print(traceback.format_exc())
        # 执行失败：发送失败结果邮件（含异常明细）
        send_result_email(
            env, False,
            f"任务执行失败。\n错误信息: {e}\n\n{traceback.format_exc()}"
        )
        return {"status": "failed", "error": str(e)}
    finally:
        con1.close()
        source_con.close()


if __name__ == '__main__':
    from loguru import logger

    try:
        main(logger)
    except Exception as e:
        logger.info(repr(e))
        print(traceback.format_exc())
    finally:
        con1.close()