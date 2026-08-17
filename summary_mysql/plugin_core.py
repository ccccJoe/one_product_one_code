import datetime
import json
import math
import re
import time
import traceback
import requests
import uuid

import pymongo
import pymysql
from bson import ObjectId

from notify_email import send_result_email

env = 'qa'

if env == 'prod':
    HOST = '10.216.3.62'
    PORT = 19923
    USERNAME = 'store_admin'
    PASSWORD = '7qutwF$voFcLVyPg'
    DB = 'activity_management'
    client = pymongo.MongoClient(
        "mongodb://customer_admin:NdwOGQwxRw2G0arh@10.216.3.66:19927,10.216.3.67:19927,10.216.3.68:19927"
        "/fdw_fns?replicaSet=replicasetMain&authSource=admin"
    )
    db2 = client["activity_management"]
    UUID = uuid.uuid1()
    TASK_ID = 28
    STORE_QUERY_URL = 'https://apim.marschina.com/zuul/yyx-cot-master/store/query/codes'
    CALENDAR_URL = 'https://apim.marschina.com/zuul/store-sops/mars/calendar'
    OTR_USER_URL = 'https://apim.marschina.com/zuul/yhx-master/open/users/otrUserInfo'
    BY_STORE_KEPLER_URL = 'https://apim.marschina.com/zuul/mdx-kepler-edge/gateway/scenario/async?scenario_uid=3e576b92-03c0-421b-af73-1d97f13048b8'
    BY_SALESMAN_KEPLER_URL = 'https://apim.marschina.com/zuul/mdx-kepler-edge/gateway/scenario/async?scenario_uid=eed10ac4-6866-4d5f-b46d-e6a243bc4ef0'
    GEO_MAPPING_URL = 'https://apim.marschina.com/zuul/unify-dict/geo_mapping/search/by/name'

elif env == 'qa':
    HOST = '10.216.3.63'
    PORT = 19923
    USERNAME = 'inkstone'
    PASSWORD = 'Inkstone@666'
    DB = 'activity_management'
    client = pymongo.MongoClient(
        "mongodb://10.216.3.63:19927,10.216.3.64:19927,10.216.3.65:19927"
        "/?replicaSet=replicasetMain&readPreference=primary&appname=MongoDB%20Compass&ssl=false"
    )
    db2 = client["activity_management"]
    UUID = uuid.uuid1()
    TASK_ID = 28
    STORE_QUERY_URL = 'https://apim-qa.marschina.com/zuul/yyx-cot-master/store/query/codes'
    CALENDAR_URL = 'https://apim-qa.marschina.com/zuul/store-sops/mars/calendar'
    OTR_USER_URL = 'https://apim-qa.marschina.com/zuul/yhx-master/open/users/otrUserInfo'
    BY_STORE_KEPLER_URL = 'https://apim-qa.marschina.com/zuul//mdx-kepler-edge/gateway/scenario/async?scenario_uid=ff678b2c-be48-4404-a0fd-03c8bf8fb8c0'
    BY_SALESMAN_KEPLER_URL = 'https://apim-qa.marschina.com/zuul//mdx-kepler-edge/gateway/scenario/async?scenario_uid=25ca6b07-7f42-4226-9f9d-5df0e3f28559'
    GEO_MAPPING_URL = 'https://apim-qa.marschina.com/zuul/unify-dict/geo_mapping/search/by/name'

else:
    HOST = '192.168.50.105'
    PORT = 3306
    USERNAME = 'inkstone'
    PASSWORD = 'Inkstone@666'
    DB = 'activity_management'
    client = pymongo.MongoClient(
       "mongodb://inkstone:Inkstone%40666@192.168.50.105:27017,192.168.50.105:27018,192.168.50.105:27019/store_mg_xg?authSource=admin&replicaSet=replicasetMain&readPreference=secondaryPreferred&appname=MongoDB%20Compass&ssl=false")
    db2 = client["activity_management"]
    UUID = uuid.uuid1()
    TASK_ID = 28
    STORE_QUERY_URL = 'https://apim-qa.marschina.com/zuul/yyx-cot-master/store/query/codes'
    CALENDAR_URL = 'https://apim-qa.marschina.com/zuul/store-sops/mars/calendar'
    OTR_USER_URL = 'https://apim-qa.marschina.com/zuul/yhx-master/open/users/otrUserInfo'
    GEO_MAPPING_URL = 'https://apim-qa.marschina.com/zuul/unify-dict/geo_mapping/search/by/name'

# MySQL 字段顺序
ALL_MYSQL_FIELDS = [
    'report_date', 'period', 'mars_date', 'activity_id', 'store_code',
    'ext_store_code', 'is_mars_store', 'store_name', 'province_name', 'city_name',
    'region_name', 'mars_region_name', 'mars_province_name', 'mars_city_cluster_name',
    'mars_city_name', 'rtm_channel_name', 'channel_name', 'channel_level2_name',
    'store_channel_name', 'yield_grade', 'supervisor_code', 'supervisor_name',
    'store_manager_code', 'store_manager_name', 'first_store_manager_code',
    'first_store_manager_name', 'cal_cover_mode', 'state', 'verify_source',
    'gaode_poi_id', 'longitude', 'latitude', 'store_addr',
    'wwy_customer_code1', 'wwy_customer_name1', 'cho_customer_code1', 'cho_customer_name1',
    'chips_customer_code1', 'chips_customer_name1', 'cereal_customer_code1', 'cereal_customer_name1',
    'first_reg_date', 'signup_date', 'first_scan_date', 'first_ref_date',
    'scan_bottles', 'scan_reward', 'ref_bottles', 'ref_reward',
    'has_real_store', 'withdraw_amount', 'is_registered', 'is_first_scan',
    'has_first_ref', 'is_first_subsidy', 'subsidy_bottles', 'repl_bottles', 'has_signup',
]

# 字段名 -> (MySQL类型, 注释)
FIELD_DEFS = {
    'report_date':              ('DATE',           '统计日期'),
    'period':                   ('VARCHAR(64)',     'P'),
    'mars_date':                ('VARCHAR(64)',     '玛氏日期'),
    'activity_id':              ('VARCHAR(64)',     '活动ID'),
    'store_code':               ('VARCHAR(64)',     '门店编码'),
    'ext_store_code':           ('VARCHAR(64)',     '第三方门店编码'),
    'is_mars_store':            ('VARCHAR(64)',     '是否玛氏门店'),
    'store_name':               ('VARCHAR(255)',    '门店名称'),
    'province_name':            ('VARCHAR(64)',     '国家省名称'),
    'city_name':                ('VARCHAR(64)',     '国家市名称'),
    'region_name':              ('VARCHAR(64)',     '国家区县名称'),
    'mars_region_name':         ('VARCHAR(64)',     '玛氏大区'),
    'mars_province_name':       ('VARCHAR(64)',     '玛氏省份'),
    'mars_city_cluster_name':   ('VARCHAR(64)',     '玛氏城市群'),
    'mars_city_name':           ('VARCHAR(64)',     '玛氏地级市'),
    'rtm_channel_name':         ('VARCHAR(64)',     'RTM渠道名称'),
    'channel_name':             ('VARCHAR(64)',     '一级渠道名称'),
    'channel_level2_name':      ('VARCHAR(64)',     '二级渠道名称'),
    'store_channel_name':       ('VARCHAR(64)',     '三级渠道名称'),
    'yield_grade':              ('VARCHAR(64)',     '产等级'),
    'supervisor_code':          ('VARCHAR(512)',    '上级主管编码'),
    'supervisor_name':          ('VARCHAR(512)',    '上级主管'),
    'store_manager_code':       ('VARCHAR(64)',     '门店负责人工号'),
    'store_manager_name':       ('VARCHAR(64)',     '门店负责人名称'),
    'first_store_manager_code': ('VARCHAR(64)',     '首次匹配的门店负责人工号'),
    'first_store_manager_name': ('VARCHAR(64)',     '首次匹配的门店负责人名称'),
    'cal_cover_mode':           ('VARCHAR(64)',     '玛氏覆盖模式'),
    'state':                    ('VARCHAR(64)',     '门店状态'),
    'verify_source':            ('VARCHAR(64)',     '门店认证来源'),
    'gaode_poi_id':             ('VARCHAR(64)',     '高德POI ID'),
    'longitude':                ('VARCHAR(32)',     '经度'),
    'latitude':                 ('VARCHAR(32)',     '纬度'),
    'store_addr':               ('VARCHAR(255)',    '门店地址'),
    'wwy_customer_code1':       ('VARCHAR(64)',     '箭牌供货商编码1'),
    'wwy_customer_name1':       ('VARCHAR(64)',     '箭牌供货商名称1'),
    'cho_customer_code1':       ('VARCHAR(64)',     '巧克力供货商编码1'),
    'cho_customer_name1':       ('VARCHAR(64)',     '巧克力供货商名称1'),
    'chips_customer_code1':     ('VARCHAR(64)',     '薯片供货商编码1'),
    'chips_customer_name1':     ('VARCHAR(64)',     '薯片供货商名称1'),
    'cereal_customer_code1':    ('VARCHAR(64)',     '谷物供货商编码1'),
    'cereal_customer_name1':    ('VARCHAR(64)',     '谷物供货商名称1'),
    'first_reg_date':           ('DATE',           '门店首次注册日期'),
    'signup_date':              ('DATE',           '活动报名日期'),
    'first_scan_date':          ('DATE',           '首瓶扫码日期'),
    'first_ref_date':           ('DATE',           '首次推荐日期'),
    'scan_bottles':             ('INT',            '门店扫码瓶数'),
    'scan_reward':              ('DECIMAL(10,2)',  '门店扫码奖励-元'),
    'ref_bottles':              ('INT',            '门店推荐瓶数'),
    'ref_reward':               ('DECIMAL(10,2)',  '门店推荐奖励-元'),
    'has_real_store':           ('INT',            '是否有实名门店（上传身份证）'),
    'withdraw_amount':          ('DECIMAL(10,2)',  '提现-元'),
    'is_registered':            ('INT',            '是否门店注册'),
    'is_first_scan':            ('INT',            '是否完成扫首瓶'),
    'has_first_ref':            ('INT',            '是否有推荐-每档活动的首次'),
    'is_first_subsidy':         ('INT',            '是否首次货补'),
    'subsidy_bottles':          ('INT',            '货补瓶数'),
    'repl_bottles':             ('INT',            '已补货瓶数'),
    'has_signup':               ('INT',            '是否有报名活动'),
}

# MongoDB 字段名 -> MySQL 字段名（直接映射，无需加工）
DIRECT_FIELDS = {
    'report_date':           'report_date',
    'activity_id':           'activity_id',
    'store_code':            'store_code',
    'ext_store_code':         'ext_store_code',
    'first_reg_date':        'first_reg_date',
    'signup_date':           'signup_date',
    'first_scan_date':       'first_scan_date',
    'first_ref_date':        'first_ref_date',
    'scan_bottles':          'scan_bottles',
    'scan_reward':           'scan_reward',
    'ref_bottles':           'ref_bottles',
    'ref_reward':            'ref_reward',
    'has_real_store':        'has_real_store',
    'withdraw_amount':       'withdraw_amount',
    'is_registered':         'is_registered',
    'is_first_scan':         'is_first_scan',
    'has_first_ref':         'has_first_ref',
    'is_first_subsidy':      'is_first_subsidy',
    'subsidy_bottles':       'subsidy_bottles',
    'repl_bottles':          'repl_bottles',
    'has_signup':            'has_signup',
}


CREATE_TABLE_SQL = """
    CREATE TABLE IF NOT EXISTS `{table}` (
        `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
        {fields},
        `ikste_create_timestamp` DATETIME DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
"""

# 需要加工的字段：ext_store_code 不为空时直接从数据源取同名字段，为空时从接口取
PROCESSED_FIELDS = [
    'period', 'mars_date', 'store_name', 'province_name', 'city_name',
    'region_name', 'mars_region_name', 'mars_province_name', 'mars_city_cluster_name',
    'mars_city_name', 'rtm_channel_name', 'channel_name', 'channel_level2_name',
    'store_channel_name', 'yield_grade', 'supervisor_code', 'supervisor_name',
    'store_manager_code', 'store_manager_name', 'first_store_manager_code',
    'first_store_manager_name', 'cal_cover_mode', 'state', 'verify_source',
    'gaode_poi_id', 'longitude', 'latitude', 'store_addr',
    'wwy_customer_code1', 'wwy_customer_name1',
    'cho_customer_code1', 'cho_customer_name1',
    'chips_customer_code1', 'chips_customer_name1',
    'cereal_customer_code1', 'cereal_customer_name1',
]

# 第三方门店（ext_store_code 不为空）时这些字段必须置为 None
COT_ONLY_FIELDS = {
    'wwy_customer_code1', 'wwy_customer_name1',
    'cho_customer_code1', 'cho_customer_name1',
    'chips_customer_code1', 'chips_customer_name1',
    'cereal_customer_code1', 'cereal_customer_name1',
    'rtm_channel_name', 'channel_name', 'channel_level2_name',
    'store_channel_name', 'yield_grade',
    'supervisor_code', 'supervisor_name',
    'store_manager_code', 'store_manager_name',
    'first_store_manager_code', 'first_store_manager_name',
    'cal_cover_mode',
}

STORE_QUERY_HEADERS = {'X-USERNAME': 'TESTDA', 'Content-Type': 'application/json'}

# MySQL 字段名 -> 接口返回字段名（不同时才需要配置）
API_FIELD_MAP = {
    'first_store_manager_code': 'store_manager_code',
    'first_store_manager_name': 'store_manager_name',
}

_store_cache = {}

def batch_query_store_info(store_codes, logger=None):
    """批量查询门店信息，结果按 code 缓存，每次最多 600 个"""
    codes_to_query = [c for c in store_codes if c and c not in _store_cache]
    for i in range(0, len(codes_to_query), 600):
        batch = codes_to_query[i:i+600]
        for attempt in range(2):
            try:
                resp = requests.post(STORE_QUERY_URL, json=batch, headers=STORE_QUERY_HEADERS, timeout=30)
                body = resp.json()
                items = (body.get('object') or []) if resp.status_code == 200 and body.get('is_success') else []
                for info in items:
                    code = info.get('code')
                    if code:
                        _store_cache[code] = info
                break
            except Exception as e:
                if attempt == 0:
                    if logger:
                        logger.warning(f"批量查询门店信息异常（第{i//600+1}批，{len(batch)}条），重试中: {e}")
                else:
                    if logger:
                        logger.warning(f"批量查询门店信息重试仍失败（第{i//600+1}批，{len(batch)}条）: {e}")
    # 查不到的标记为空字典，避免重复请求
    for c in codes_to_query:
        if c not in _store_cache:
            _store_cache[c] = {}


def get_store_info(store_code):
    return _store_cache.get(store_code, {})


_supervisor_cache = {}

def batch_query_supervisor(mgr_codes, logger=None):
    """批量查询上级信息，结果按 emp_code 缓存，每次最多 600 个"""
    codes_to_query = [c for c in mgr_codes if c and c not in _supervisor_cache]
    for i in range(0, len(codes_to_query), 600):
        batch = codes_to_query[i:i+600]
        for attempt in range(2):
            try:
                resp = requests.post(OTR_USER_URL, json=batch, headers=STORE_QUERY_HEADERS, timeout=30)
                body = resp.json()
                items = (body.get('object') or []) if resp.status_code == 200 and body.get('is_success') else []
                for info in items:
                    code = info.get('emp_code')
                    if code:
                        _supervisor_cache[code] = {
                            'code': info.get('parent_emp_code'),
                            'name': info.get('parent_emp_name'),
                        }
                break
            except Exception as e:
                if attempt == 0:
                    if logger:
                        logger.warning(f"批量查询上级信息异常（第{i//600+1}批，{len(batch)}条），重试中: {e}")
                else:
                    if logger:
                        logger.warning(f"批量查询上级信息重试仍失败（第{i//600+1}批，{len(batch)}条）: {e}")
    for c in codes_to_query:
        if c not in _supervisor_cache:
            _supervisor_cache[c] = {}


def get_supervisor(mgr_code):
    return _supervisor_cache.get(mgr_code, {})


_geo_cache = {}  # key: (province_name, city_name, region_name) -> geo info dict

def batch_query_geo(items):
    """
    items: list of (province_name, city_name, region_name)
    批量查询地理映射，结果按 tuple key 缓存，每次最多 1000 条
    """
    to_query = list({t for t in items if t not in _geo_cache})
    for i in range(0, len(to_query), 1000):
        batch = to_query[i:i+1000]
        payload = [
            {'id': idx, 'province_name': t[0], 'city_name': t[1], 'region_name': t[2]}
            for idx, t in enumerate(batch)
        ]
        try:
            resp = requests.post(GEO_MAPPING_URL, json=payload, headers=STORE_QUERY_HEADERS, timeout=30)
            body = resp.json()
            result_list = (body.get('object') or []) if resp.status_code == 200 and body.get('is_success') else []
            for row in result_list:
                key = batch[row['id']]
                _geo_cache[key] = row
        except Exception:
            pass
    for t in to_query:
        if t not in _geo_cache:
            _geo_cache[t] = {}


def get_geo(province_name, city_name, region_name):
    return _geo_cache.get((province_name, city_name, region_name), {})


_calendar_cache = {}

def query_calendar(report_date):
    if report_date in _calendar_cache:
        return _calendar_cache[report_date]
    try:
        resp = requests.get(CALENDAR_URL, params={'date': report_date}, headers=STORE_QUERY_HEADERS, timeout=10)
        body = resp.json()
        result = body.get('object', {}) if resp.status_code == 200 and body.get('is_success') else {}
    except Exception:
        result = {}
    _calendar_cache[report_date] = result
    return result


def gcj02_to_wgs84(lng, lat):
    """高德/腾讯坐标系 GCJ-02 转 WGS84"""
    try:
        lng = float(lng)
        lat = float(lat)
    except (TypeError, ValueError):
        return lng, lat

    a = 6378245.0
    ee = 0.00669342162296594323

    # 中国境外不偏移
    if lng < 72.004 or lng > 137.8347 or lat < 0.8293 or lat > 55.8271:
        return lng, lat

    def _transform_lat(x, y):
        ret = -100.0 + 2.0 * x + 3.0 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * math.sqrt(abs(x))
        ret += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
        ret += (20.0 * math.sin(y * math.pi) + 40.0 * math.sin(y / 3.0 * math.pi)) * 2.0 / 3.0
        ret += (160.0 * math.sin(y / 12.0 * math.pi) + 320 * math.sin(y * math.pi / 30.0)) * 2.0 / 3.0
        return ret

    def _transform_lng(x, y):
        ret = 300.0 + x + 2.0 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * math.sqrt(abs(x))
        ret += (20.0 * math.sin(6.0 * x * math.pi) + 20.0 * math.sin(2.0 * x * math.pi)) * 2.0 / 3.0
        ret += (20.0 * math.sin(x * math.pi) + 40.0 * math.sin(x / 3.0 * math.pi)) * 2.0 / 3.0
        ret += (150.0 * math.sin(x / 12.0 * math.pi) + 300.0 * math.sin(x / 30.0 * math.pi)) * 2.0 / 3.0
        return ret

    dlat = _transform_lat(lng - 105.0, lat - 35.0)
    dlng = _transform_lng(lng - 105.0, lat - 35.0)
    radlat = lat / 180.0 * math.pi
    magic = math.sin(radlat)
    magic = 1 - ee * magic * magic
    sqrtmagic = math.sqrt(magic)
    dlat = (dlat * 180.0) / ((a * (1 - ee)) / (magic * sqrtmagic) * math.pi)
    dlng = (dlng * 180.0) / (a / sqrtmagic * math.cos(radlat) * math.pi)
    mglat = lat + dlat
    mglng = lng + dlng
    return lng * 2 - mglng, lat * 2 - mglat


def init_task_record(cursor, conn):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS `task_record` (
            `id`                     INT PRIMARY KEY,
            `last_update_time`       DATETIME,
            `progress`               TEXT,
            `last_task_instance_uid` VARCHAR(64),
            `status`                 INT DEFAULT 1
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)
    conn.commit()

    cursor.execute("SELECT COUNT(*) FROM `task_record` WHERE `id` = %s", (TASK_ID,))
    if cursor.fetchone()[0] == 0:
        cursor.execute(
            "INSERT INTO `task_record` (`id`, `last_update_time`, `progress`, `last_task_instance_uid`, `status`)"
            " VALUES (%s, %s, %s, %s, %s)",
            (TASK_ID, datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), '{}', str(UUID), 1)
        )
        conn.commit()


def check(cursor):
    cursor.execute("SELECT * FROM `task_record` WHERE `id` = {}".format(TASK_ID))
    row = cursor.fetchone()
    return json.loads(row[2]), row[4]


def record_task(cursor, conn, data, logger):
    sql = ("UPDATE `task_record` SET `last_update_time`='{}', "
           "`last_task_instance_uid`='{}', `status`=0 WHERE `id`={}").format(
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), UUID, TASK_ID)
    try:
        cursor.execute(sql)
        conn.commit()
    except Exception:
        logger.error(traceback.format_exc())
        conn.rollback()


def end(cursor, conn, data, status, logger):
    sql = ("UPDATE `task_record` SET `last_update_time`='{}', "
           "`last_task_instance_uid`='{}', `status`={}, `progress`='{}' WHERE `id`={}").format(
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        UUID, status, json.dumps(data), TASK_ID)
    try:
        cursor.execute(sql)
        conn.commit()
    except Exception:
        logger.error(traceback.format_exc())
        conn.rollback()


def main(logger):
    conn = pymysql.connect(
        host=HOST, port=PORT, user=USERNAME, password=PASSWORD,
        database=DB, charset='utf8mb4',
    )
    cursor = conn.cursor()

    init_task_record(cursor, conn)

    data, status = check(cursor)

    # 找所有目标集合
    all_collections = db2.list_collection_names()
    target_collections = [c for c in all_collections if re.match(r'^activity_data_', c)]
    logger.info(f"找到 {len(target_collections)} 个集合: {target_collections}")

    # 为新发现的集合补充初始时间窗口
    for col_name in target_collections:
        if col_name not in data:
            data[col_name] = {'start_time': '2025-01-01 00:00:00', 'end_time': '2025-01-01 00:00:00', 'done': False}

    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 按 status 确定每个集合本次的时间窗口
    col_windows = {}
    for col_name in target_collections:
        col_data = data[col_name]
        if status == 1:
            col_windows[col_name] = (col_data['end_time'], now)
        else:
            col_windows[col_name] = (col_data['start_time'], col_data['end_time'])

    if status == 1:
        logger.info("执行新的任务：code: 1")
        for col_name in target_collections:
            data[col_name]['start_time'] = col_windows[col_name][0]
            data[col_name]['end_time']   = col_windows[col_name][1]
            data[col_name]['done']       = False
        record_task(cursor, conn, data, logger)
    elif status == 0:
        logger.info("任务运行中：code: 0")
        first_col = target_collections[0] if target_collections else None
        if first_col:
            last_start = datetime.datetime.strptime(data[first_col]['start_time'], '%Y-%m-%d %H:%M:%S')
            if datetime.datetime.now() - datetime.timedelta(seconds=7200) > last_start:
                logger.warning("当前已有同一算子运行中但已超时，将无视任务状态立即执行")
    else:
        logger.info(f"执行上一次失败的任务：code: {status}")

    logger.info(f"执行参数：{ {c: col_windows[c] for c in target_collections} }")

    # 建表 SQL 只需生成一次
    field_defs    = ',\n        '.join([
        f'`{f}` {FIELD_DEFS[f][0]} COMMENT \'{FIELD_DEFS[f][1]}\'' if f in FIELD_DEFS else f'`{f}` TEXT'
        for f in ALL_MYSQL_FIELDS
    ])
    col_names_sql = ', '.join([f'`{f}`' for f in ALL_MYSQL_FIELDS])
    placeholders  = ', '.join(['%s'] * len(ALL_MYSQL_FIELDS))

    try:
        written_per_col = {}  # 各集合写入条数，用于结果邮件
        for col_name in target_collections:
            # 重试时跳过上次已成功的集合
            if status != 1 and data.get(col_name, {}).get('done'):
                logger.info(f"集合 {col_name} 上次已成功，跳过")
                continue

            cursor.execute(CREATE_TABLE_SQL.format(table=col_name, fields=field_defs))
            conn.commit()

            start_time, end_time = col_windows[col_name]
            start_hex = hex(int(time.mktime(time.strptime(start_time, "%Y-%m-%d %H:%M:%S"))))[2:]
            end_hex   = hex(int(time.mktime(time.strptime(end_time,   "%Y-%m-%d %H:%M:%S"))))[2:]
            oid_start = ObjectId(start_hex + "0000000000000000")
            oid_end   = ObjectId(end_hex   + "0000000000000000")

            docs = list(db2[col_name].find({
                '$and': [
                    {'_id': {'$gte': oid_start}},
                    {'_id': {'$lt':  oid_end}},
                ]
            }))
            if not docs:
                logger.info(f"集合 {col_name} 时间窗口内无新数据")
                continue

            insert_sql = f"INSERT INTO `{col_name}` ({col_names_sql}) VALUES ({placeholders})"

            # 批量查询 COT 门店信息（ext_store_code 为空的）
            cot_store_codes = set()
            for doc in docs:
                for item in doc.get('data', []):
                    if not item.get('ext_store_code'):
                        code = item.get('store_code')
                        if code:
                            cot_store_codes.add(code)
            if cot_store_codes:
                batch_query_store_info(list(cot_store_codes), logger)

            # 查询当前集合中已存在记录的 first_store_manager_code/name（按 store_code 取最新一条）
            existing_first_mgr = {}
            if cot_store_codes:
                fmt = ','.join(['%s'] * len(cot_store_codes))
                cursor.execute(
                    f"SELECT store_code, first_store_manager_code, first_store_manager_name FROM `{col_name}`"
                    f" WHERE store_code IN ({fmt}) AND first_store_manager_code IS NOT NULL"
                    f" GROUP BY store_code",
                    list(cot_store_codes)
                )
                for row in cursor.fetchall():
                    existing_first_mgr[row[0]] = {'code': row[1], 'name': row[2]}

            # 收集所有 COT 门店的 store_manager_code，批量查上级信息
            mgr_codes = set()
            for code in cot_store_codes:
                mgr_code = get_store_info(code).get('store_manager_code')
                if mgr_code:
                    mgr_codes.add(mgr_code)
            if mgr_codes:
                batch_query_supervisor(list(mgr_codes), logger)

            # 收集第三方门店的 (province_name, city_name, region_name) 三元组，批量查地理映射
            geo_keys = set()
            for doc in docs:
                for item in doc.get('data', []):
                    if item.get('ext_store_code'):
                        key = (item.get('province_name'), item.get('city_name'), item.get('region_name'))
                        if any(key):
                            geo_keys.add(key)
            logger.info(f"集合 {col_name} 第三方门店地理映射查询 {len(geo_keys)} 组")
            if geo_keys:
                batch_query_geo(list(geo_keys))

            rows = []
            for doc in docs:
                for item in doc.get('data', []):
                    ext_store_code = item.get('ext_store_code')
                    store_info = {} if ext_store_code else get_store_info(item.get('store_code', ''))

                    report_date = item.get('report_date', '')
                    calendar_info = query_calendar(report_date) if report_date else {}
                    cal_period = calendar_info.get('period')
                    cal_week = calendar_info.get('week', '')
                    cal_mars_day = calendar_info.get('mars_day', '')
                    cal_mars_date = f"{cal_week}D{cal_mars_day[-1]}" if cal_week and cal_mars_day else None

                    # 第三方门店：数据源经纬度是 GCJ-02，转换为 WGS84
                    converted_lng, converted_lat = None, None
                    if ext_store_code:
                        src_lng = item.get('longitude')
                        src_lat = item.get('latitude')
                        if src_lng and src_lat:
                            converted_lng, converted_lat = gcj02_to_wgs84(src_lng, src_lat)

                    row = []
                    for mysql_field in ALL_MYSQL_FIELDS:
                        # 第三方门店时这些字段必须置 None
                        if ext_store_code and mysql_field in COT_ONLY_FIELDS:
                            val = None
                        elif mysql_field == 'is_mars_store':
                            val = 'COT' if not ext_store_code else '非COT'
                        elif mysql_field == 'period':
                            val = cal_period
                        elif mysql_field == 'mars_date':
                            val = cal_mars_date
                        elif mysql_field == 'longitude' and ext_store_code:
                            val = converted_lng
                        elif mysql_field == 'latitude' and ext_store_code:
                            val = converted_lat
                        elif mysql_field == 'cal_cover_mode':
                            raw = item.get('cover_mode') if ext_store_code else store_info.get('cover_mode')
                            if raw and '线路外' in raw:
                                val = '线路外拜访'
                            elif raw:
                                val = '线路内拜访'
                            else:
                                val = None
                        elif mysql_field in DIRECT_FIELDS:
                            source = doc if mysql_field == 'activity_id' else item
                            val = source.get(DIRECT_FIELDS[mysql_field])
                            if isinstance(val, (ObjectId, datetime.datetime)):
                                val = str(val)
                        elif mysql_field in PROCESSED_FIELDS:
                            if ext_store_code:
                                # 第三方门店：mars_xxx_name 系列从地理映射接口取，其余取同名字段
                                if mysql_field in ('mars_region_name', 'mars_province_name',
                                                   'mars_city_cluster_name', 'mars_city_name'):
                                    geo = get_geo(item.get('province_name'), item.get('city_name'), item.get('region_name'))
                                    val = geo.get(mysql_field)
                                else:
                                    val = item.get(mysql_field)
                            else:
                                # COT 门店：从接口返回数据取
                                if mysql_field in ('supervisor_code', 'supervisor_name'):
                                    mgr_code = store_info.get('store_manager_code')
                                    sup = get_supervisor(mgr_code)
                                    val = sup.get('code') if mysql_field == 'supervisor_code' else sup.get('name')
                                elif mysql_field in ('first_store_manager_code', 'first_store_manager_name'):
                                    # 优先用历史值，没有历史值时用接口的 store_manager_*
                                    store_code = item.get('store_code', '')
                                    hist = existing_first_mgr.get(store_code)
                                    if hist:
                                        val = hist['code'] if mysql_field == 'first_store_manager_code' else hist['name']
                                    else:
                                        api_key = API_FIELD_MAP.get(mysql_field, mysql_field)
                                        val = store_info.get(api_key)
                                else:
                                    api_key = API_FIELD_MAP.get(mysql_field, mysql_field)
                                    val = store_info.get(api_key)
                        else:
                            val = None
                        row.append(val)
                    rows.append(tuple(row))

            cursor.executemany(insert_sql, rows)
            conn.commit()
            data[col_name]['done'] = True
            record_task(cursor, conn, data, logger)
            written_per_col[col_name] = len(rows)
            logger.info(f"集合 {col_name} 写入 {len(rows)} 条记录")

        end(cursor, conn, data, 1, logger)

        # 同步成功后，异步触发 Kepler 通知（fire-and-forget）
        try:
            requests.get(BY_STORE_KEPLER_URL, headers=STORE_QUERY_HEADERS, timeout=1)
            requests.get(BY_SALESMAN_KEPLER_URL, headers=STORE_QUERY_HEADERS, timeout=1)
        except Exception:
            pass

        return {
            "status": "success",
            "collections": target_collections,
            "written_per_col": written_per_col,
            "rows": sum(written_per_col.values()),
        }
    except Exception as e:
        logger.error(traceback.format_exc())
        conn.rollback()
        end(cursor, conn, data, -1, logger)
        raise
    finally:
        cursor.close()
        conn.close()


def execute(input_parameters, hyperparameters, tid, running_environment, logger):
    try:
        result = main(logger)
        # 执行成功：发送成功结果邮件
        col_detail = "\n".join(f"  - {c}: {result['written_per_col'].get(c, 0)} 条" for c in result.get('collections', []))
        send_result_email(
            env, True,
            f"任务执行成功。\n"
            f"处理后写入: {result.get('rows')} 条\n"
            f"MongoDB集合列表:\n{col_detail}"
        )
        return result
    except Exception as e:
        logger.info(repr(e))
        print(traceback.format_exc())
        # 执行失败：发送失败结果邮件
        send_result_email(
            env, False,
            f"任务执行失败。\n错误信息: {e}\n\n{traceback.format_exc()}"
        )
        return {'data': {'status': 'failed', 'error': str(e)}}
    finally:
        client.close()


if __name__ == '__main__':
    from loguru import logger

    try:
        main(logger)
    except Exception as e:
        logger.info(repr(e))
        print(traceback.format_exc())
    finally:
        client.close()
