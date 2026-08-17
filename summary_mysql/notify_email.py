# coding: utf-8
"""任务结果邮件通知模块（独立模块，import 使用，不影响算子原有功能）"""
import smtplib
import logging
from email.mime.text import MIMEText
from email.header import Header

logger = logging.getLogger(__name__)

# 收件人与发件配置
TO_ADDRS = ["weminmin@inkstone.tech", "gaoge@inkstone.tech", "wujiaqi@inkstone.tech", "wusijing@inkstone.tech", "chenmengjie@inkstone.tech", "linruihong@inkstone.tech", "caiqiao@inkstone.tech"]
FROM_ADDR = "inkstone.cot@effem.com"
SMTP_HOST = "Internalmail.effem.com"
SMTP_PORT = 25

# 算子名称，用于邮件主题区分
TASK_NAME = "活动数据同步(MongoDB -> MySQL)"


def _env_label(env):
    """env 变量转中文前缀（prod/qa/其它）"""
    if env == "prod":
        return "PROD"
    elif env == "qa":
        return "QA"
    return "ST"


def send_result_email(env, success, detail):
    """发送任务结果邮件

    env: 运行环境（prod/qa/dev）
    success: True 成功 / False 失败
    detail: 邮件正文明细
    """
    try:
        env_prefix = _env_label(env)
        status = "成功" if success else "失败"
        subject = f"{status} {env_prefix} 一物一码 {TASK_NAME} 执行"
        # 失败时主题前加"特急:"前缀，便于快速识别告警
        if not success:
            subject = f"特急: {subject}"

        msg = MIMEText(detail, 'plain', 'utf-8')
        msg['Subject'] = Header(subject, 'utf-8')
        msg['From'] = FROM_ADDR
        msg['To'] = ", ".join(TO_ADDRS)

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.sendmail(FROM_ADDR, TO_ADDRS, msg.as_string())

        logger.info(f"结果邮件发送成功: {subject}")
    except Exception as e:
        # 发邮件失败不能影响主流程，仅记录日志
        logger.error(f"结果邮件发送失败: {e}")
