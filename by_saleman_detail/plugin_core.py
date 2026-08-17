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
TASK_ID = 30  # TODO: 部署时替换为本算子实际分配的任务 ID（与 by店 算子的 29 区分，同库共用 task_record）


CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS activity_exec_by_salesman (
    id                          BIGINT AUTO_INCREMENT PRIMARY KEY,
    report_generate_date        DATE            COMMENT '生成报告日期',
    data_date                   DATE            COMMENT '数据日期',
    period                      VARCHAR(64)     COMMENT 'P',
    mars_date                   VARCHAR(64)     COMMENT '玛氏日期',
    activity_id                 VARCHAR(64)     COMMENT '活动ID',
    store_manager_code          VARCHAR(64)     COMMENT '门店负责人工号',
    store_manager_name          VARCHAR(64)     COMMENT '门店负责人名称',
    mars_region_name            VARCHAR(64)     COMMENT '玛氏大区',
    mars_province_name          VARCHAR(64)     COMMENT '玛氏省份',
    mars_city_cluster_name      VARCHAR(64)     COMMENT '玛氏城市群',
    mars_city_name              VARCHAR(64)     COMMENT '玛氏地级市',
    mars_region_name_current    VARCHAR(64)     COMMENT '玛氏大区_当前',
    mars_province_name_current  VARCHAR(64)     COMMENT '玛氏省份_当前',
    mars_city_cluster_name_current VARCHAR(64)  COMMENT '玛氏城市群_当前',
    mars_city_name_current      VARCHAR(64)     COMMENT '玛氏地级市_当前',
    rtm_channel_name            VARCHAR(64)     COMMENT 'RTM渠道名称',
    cal_cover_mode              VARCHAR(64)     COMMENT '玛氏覆盖模式',
    supervisor_code             VARCHAR(512)    COMMENT '上级主管编码',
    supervisor_name             VARCHAR(512)    COMMENT '上级主管',
    is_registered               INT            COMMENT '门店注册数',
    is_first_scan               INT            COMMENT '完成扫首瓶门店数',
    has_first_ref               INT            COMMENT '门店有推荐（消费者完成兑奖）门店数',
    has_real_store              INT            COMMENT '实名认证门店数（上传身份证）',
    withdraw_store_cnt          INT            COMMENT '提现门店数',
    scan_reward                 DECIMAL(10,2)   COMMENT '门店扫码奖励-元',
    ref_bottles                 INT             COMMENT '门店推荐瓶数',
    ref_reward                  DECIMAL(10,2)   COMMENT '门店推荐奖励-元',
    withdraw_amount             DECIMAL(10,2)   COMMENT '提现总金额',
    ikste_create_timestamp                 DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '数据插入时间',
    KEY idx_dedup_key (activity_id, store_manager_code, rtm_channel_name, cal_cover_mode)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""


def get_source_tables():
    """获取源库中所有以 activity_data_ 开头的表名"""
    source_cursor.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema = %s AND table_name LIKE 'activity\\_data\\_%%'",
        (SOURCE_DB,)
    )
    return [row[0] for row in source_cursor.fetchall()]


def get_table_columns(table_name):
    """获取源表的列名集合"""
    source_cursor.execute(
        "SELECT column_name FROM information_schema.columns "
        "WHERE table_schema = %s AND table_name = %s",
        (SOURCE_DB, table_name),
    )
    return {row[0] for row in source_cursor.fetchall()}


def query_calendar(data_date):
    """按数据日期查玛氏日历接口，返回 (period, mars_date)；失败返回 (None, None)"""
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


def main(logger, report_generate_date=None):
    # 若不存在则创建 activity_exec_by_salesman 表
    cursor.execute(CREATE_TABLE_SQL)
    con1.commit()
    logger.info("activity_exec_by_salesman 表已就绪")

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
        # agg1: key=(activity_id, first_mgr_code, rtm, cover) -> 首次锁定KPI
        # agg2: key=(activity_id, mgr_code, rtm, cover)       -> 分段KPI + 基础字段
        # 输出时以 agg2 为主，从 agg1 补入首次锁定KPI；TTL 汇总只从 agg2 生成，避免重复
        agg1 = {}
        agg2 = {}
        # 地理计数：key=(activity_id, mgr_code)，与 rtm/cover 无关
        mgr_geo_counter = {}  # key=(activity_id, mgr_code) -> {geo_tuple: set(store_codes)}
        mgr_geo_latest  = {}  # key=(activity_id, mgr_code) -> geo_tuple（同门店数时取最新）

        for current_table in tables:
            cols = get_table_columns(current_table)
            required = {'ext_store_code', 'activity_id', 'store_manager_code', 'store_manager_name',
                        'first_store_manager_code', 'rtm_channel_name', 'cal_cover_mode',
                        'store_code'}
            if not required.issubset(cols):
                logger.warning(f"{current_table} 缺少必要字段，跳过")
                continue

            if cutoff_date is not None and 'report_date' in cols:
                source_cursor.execute(
                    f"SELECT * FROM `{current_table}` WHERE (ext_store_code IS NULL OR ext_store_code = '') AND `report_date` < %s",
                    (cutoff_date,),
                )
            else:
                source_cursor.execute(f"SELECT * FROM `{current_table}` WHERE (ext_store_code IS NULL OR ext_store_code = '')")
            col_names = [d[0] for d in source_cursor.description]
            ci = {c: i for i, c in enumerate(col_names)}

            def g(row, col, default=None):
                return row[ci[col]] if col in ci else default

            table_read = 0
            for row in source_cursor.fetchall():
                table_read += 1
                activity_id    = g(row, 'activity_id')
                mgr_code       = g(row, 'store_manager_code')
                mgr_name       = g(row, 'store_manager_name')
                first_mgr_code = g(row, 'first_store_manager_code') or mgr_code
                rtm            = g(row, 'rtm_channel_name')
                cover          = g(row, 'cal_cover_mode')
                store_code     = g(row, 'store_code')
                geo = (
                    g(row, 'mars_region_name', ''),
                    g(row, 'mars_province_name', ''),
                    g(row, 'mars_city_cluster_name', ''),
                    g(row, 'mars_city_name', ''),
                )
                # 地理计数按 (activity_id, mgr_code) 统计，跨 rtm/cover
                # 记录每个地理组合下的门店集合（去重）
                geo_key = (activity_id, mgr_code)
                gc = mgr_geo_counter.setdefault(geo_key, {})
                gc.setdefault(geo, set()).add(store_code)
                mgr_geo_latest[geo_key] = geo

                def _new_slot(code, name):
                    return {
                        'activity_id': activity_id, 'store_manager_code': code,
                        'store_manager_name': name, 'rtm_channel_name': rtm,
                        'cal_cover_mode': cover,
                        'supervisor_code': g(row, 'supervisor_code'),
                        'supervisor_name': g(row, 'supervisor_name'),
                        'is_registered_stores': set(), 'is_first_scan_stores': set(),
                        'has_first_ref_stores': set(), 'has_real_store_stores': set(),
                        'withdraw_store_cnt_stores': set(),
                        'scan_reward': 0.0, 'ref_bottles': 0, 'ref_reward': 0.0,
                        'withdraw_amount': 0.0,
                    }

                # 场景1：首次锁定KPI 归给 first_mgr_code
                key1 = (activity_id, first_mgr_code, rtm, cover)
                if key1 not in agg1:
                    first_mgr_name = g(row, 'first_store_manager_name') or (mgr_name if first_mgr_code == mgr_code else '')
                    agg1[key1] = _new_slot(first_mgr_code, first_mgr_name)
                a1 = agg1[key1]
                if g(row, 'is_registered') and store_code:
                    a1['is_registered_stores'].add(store_code)
                if g(row, 'is_first_scan') and store_code:
                    a1['is_first_scan_stores'].add(store_code)
                if g(row, 'has_first_ref') and store_code:
                    a1['has_first_ref_stores'].add(store_code)
                if g(row, 'has_real_store') and store_code:
                    a1['has_real_store_stores'].add(store_code)
                if (g(row, 'withdraw_amount') or 0) > 0 and store_code:
                    a1['withdraw_store_cnt_stores'].add(store_code)
                if first_mgr_code == mgr_code:
                    a1['store_manager_name'] = mgr_name
                    a1['supervisor_code'] = g(row, 'supervisor_code') or a1['supervisor_code']
                    a1['supervisor_name'] = g(row, 'supervisor_name') or a1['supervisor_name']

                # 场景2：分段KPI 归给当前 mgr_code
                key2 = (activity_id, mgr_code, rtm, cover)
                if key2 not in agg2:
                    agg2[key2] = _new_slot(mgr_code, mgr_name)
                a2 = agg2[key2]
                a2['scan_reward']     += float(g(row, 'scan_reward') or 0)
                a2['ref_bottles']     += int(g(row, 'ref_bottles') or 0)
                a2['ref_reward']      += float(g(row, 'ref_reward') or 0)
                a2['withdraw_amount'] += float(g(row, 'withdraw_amount') or 0)
                a2['supervisor_code'] = g(row, 'supervisor_code') or a2['supervisor_code']
                a2['supervisor_name'] = g(row, 'supervisor_name') or a2['supervisor_name']
                a2['store_manager_name'] = mgr_name

            progress['table_rows'][current_table] = table_read
            progress['read_rows'] += table_read
            logger.info(f"{current_table} 读取 {table_read} 条")

        # 将 agg1 的首次锁定KPI 合并到 agg2 对应 key 上
        # agg2 中不存在的 key（负责人已变、新负责人无分段数据）也需要输出
        merged = {}
        for key, a in agg2.items():
            merged[key] = dict(a)
        # agg1 中 key 不在 agg2 里的（首次负责人已离开，当前无分段数据），也需输出
        for key, a in agg1.items():
            if key not in merged:
                merged[key] = dict(a)
            else:
                merged[key]['is_registered_stores']  = a['is_registered_stores']
                merged[key]['is_first_scan_stores']  = a['is_first_scan_stores']
                merged[key]['has_first_ref_stores']  = a['has_first_ref_stores']
                merged[key]['has_real_store_stores'] = a['has_real_store_stores']
                merged[key]['withdraw_store_cnt_stores'] = a['withdraw_store_cnt_stores']

        def _make_ttl_slot(a, rtm_val, cover_val):
            return {
                'activity_id': a['activity_id'], 'store_manager_code': a['store_manager_code'],
                'store_manager_name': a['store_manager_name'], 'rtm_channel_name': rtm_val,
                'cal_cover_mode': cover_val,
                'supervisor_code': a['supervisor_code'], 'supervisor_name': a['supervisor_name'],
                'is_registered_stores': set(), 'is_first_scan_stores': set(),
                'has_first_ref_stores': set(), 'has_real_store_stores': set(),
                'withdraw_store_cnt_stores': set(),
                'scan_reward': 0.0, 'ref_bottles': 0, 'ref_reward': 0.0,
                'withdraw_amount': 0.0,
            }

        def _add_to(t, a):
            t['is_registered_stores']  |= a['is_registered_stores']
            t['is_first_scan_stores']  |= a['is_first_scan_stores']
            t['has_first_ref_stores']  |= a['has_first_ref_stores']
            t['has_real_store_stores'] |= a['has_real_store_stores']
            t['withdraw_store_cnt_stores'] |= a['withdraw_store_cnt_stores']
            t['scan_reward']     += a['scan_reward']
            t['ref_bottles']     += a['ref_bottles']
            t['ref_reward']      += a['ref_reward']
            t['withdraw_amount'] += a['withdraw_amount']

        # TTL1：同 (activity_id, store_manager_code, rtm) 汇总所有覆盖模式，cal_cover_mode='TTL'
        ttl_agg = {}
        for key, a in merged.items():
            ttl_key = (a['activity_id'], a['store_manager_code'], a['rtm_channel_name'])
            if ttl_key not in ttl_agg:
                ttl_agg[ttl_key] = _make_ttl_slot(a, a['rtm_channel_name'], 'TTL')
            _add_to(ttl_agg[ttl_key], a)

        # TTL2：同 (activity_id, store_manager_code) 汇总所有渠道+覆盖模式，rtm='TTL', cover='TTL'
        total_agg = {}
        for key, a in merged.items():
            tot_key = (a['activity_id'], a['store_manager_code'])
            if tot_key not in total_agg:
                total_agg[tot_key] = _make_ttl_slot(a, 'TTL', 'TTL')
            _add_to(total_agg[tot_key], a)

        # 前置计算（读源表+聚合）耗时较长，目标库连接 con1 可能已空闲超时被断开，写入前先重连
        con1.ping(reconnect=True)

        # 幂等重跑：写入前先清掉本次执行日期(report_generate_date)已存在的数据，避免重复执行产生当天重复行。
        # 仅删当天数据，不影响历史；与下方 INSERT 同属一个事务，失败整体回滚。
        cursor.execute("DELETE FROM `activity_exec_by_salesman` WHERE `report_generate_date` = %s", (report_generate_date,))
        deleted = cursor.rowcount
        if deleted:
            logger.info(f"清理本次执行日期({report_generate_date})已存在数据 {deleted} 条后重新写入")

        def make_row(a):
            geo_key = (a['activity_id'], a['store_manager_code'])
            gc = mgr_geo_counter.get(geo_key, {})
            if gc:
                # 取门店数最多的地理组合
                max_store_cnt = max(len(stores) for stores in gc.values())
                latest_geo = mgr_geo_latest.get(geo_key)
                # 同门店数时取最新
                if latest_geo and len(gc.get(latest_geo, set())) == max_store_cnt:
                    top_geo = latest_geo
                else:
                    top_geo = max(gc, key=lambda g: len(gc[g]))
            else:
                top_geo = ('', '', '', '')
            return (
                report_generate_date, data_date,
                period, mars_date, a['activity_id'],
                a['store_manager_code'], a['store_manager_name'],
                top_geo[0], top_geo[1], top_geo[2], top_geo[3],
                top_geo[0], top_geo[1], top_geo[2], top_geo[3],
                a['rtm_channel_name'], a['cal_cover_mode'],
                a['supervisor_code'], a['supervisor_name'],
                len(a['is_registered_stores']), len(a['is_first_scan_stores']),
                len(a['has_first_ref_stores']), len(a['has_real_store_stores']),
                len(a['withdraw_store_cnt_stores']),
                round(a['scan_reward'], 2), a['ref_bottles'],
                round(a['ref_reward'], 2), round(a['withdraw_amount'], 2),
            )

        # 按 (活动ID, 负责人工号) 分组，组内按层级排序：明细(0) -> 渠道TTL(1) -> 总计TTL(2)
        # 使同一负责人的所有数据连续排列，便于逐个负责人查看
        all_slots = (
            [(a, 0) for a in merged.values()]
            + [(a, 1) for a in ttl_agg.values()]
            + [(a, 2) for a in total_agg.values()]
        )
        all_slots.sort(key=lambda x: (
            x[0]['activity_id'] or '', x[0]['store_manager_code'] or '',
            x[1], x[0]['rtm_channel_name'] or '', x[0]['cal_cover_mode'] or '',
        ))
        rows = [make_row(a) for a, _ in all_slots]

        if rows:
            cursor.executemany("""
                INSERT INTO `activity_exec_by_salesman` (
                    report_generate_date, data_date, period, mars_date, activity_id,
                    store_manager_code, store_manager_name,
                    mars_region_name, mars_province_name, mars_city_cluster_name, mars_city_name,
                    mars_region_name_current, mars_province_name_current,
                    mars_city_cluster_name_current, mars_city_name_current,
                    rtm_channel_name, cal_cover_mode,
                    supervisor_code, supervisor_name,
                    is_registered, is_first_scan, has_first_ref,
                    has_real_store, withdraw_store_cnt,
                    scan_reward, ref_bottles, ref_reward, withdraw_amount
                ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """, rows)

        con1.commit()
        progress['inserted_rows'] = len(rows)
        progress['finish_time'] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        end(progress, 1)
        logger.info(f"全部完成，读取 {progress['read_rows']} 条，写入 {len(rows)} 条")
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