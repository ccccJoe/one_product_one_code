import datetime
import json
import re
import time
import traceback
import uuid

import pymongo
from bson import ObjectId

env = 'prod'

if env == 'prod':
    # 连接mongo
    client = pymongo.MongoClient(
        "mongodb://customer_admin:NdwOGQwxRw2G0arh@10.216.3.66:19927,10.216.3.67:19927,10.216.3.68:19927/fdw_fns?replicaSet=replicasetMain&authSource=admin")
    db = client["activity_management"]
    UUID = uuid.uuid1()
    
elif env == 'qa':
    # 连接mongo
    client = pymongo.MongoClient(
        "mongodb://10.216.3.63:19927,10.216.3.64:19927,10.216.3.65:19927/?replicaSet=replicasetMain&readPreference=primary&appname=MongoDB%20Compass&ssl=false")
    db = client["activity_management"]
    UUID = uuid.uuid1()
    
else:
    # 连接mongo
    client = pymongo.MongoClient(
        "mongodb://inkstone:Inkstone%40666@192.168.50.105:27017,192.168.50.105:27018,192.168.50.105:27019/store_mg_xg?authSource=admin&replicaSet=replicasetMain&readPreference=secondaryPreferred&appname=MongoDB%20Compass&ssl=false")
    db = client["activity_management"]
    UUID = uuid.uuid1()
    


def parse_json_data(data, field_name):
    """兼容平台传入的字典或 JSON 字符串。"""
    if isinstance(data, str):
        try:
            return json.loads(data)
        except json.JSONDecodeError as e:
            raise ValueError(f'{field_name} 不是合法 JSON 字符串：{str(e)}')
    return data


def validate_template_id(template_id):
    """校验 template_id，避免生成异常集合名。"""
    if template_id is None:
        raise ValueError('req_data 中缺少 template_id')

    template_id = str(template_id).strip()
    if not template_id:
        raise ValueError('req_data.template_id 不能为空')
    if not re.fullmatch(r'[A-Za-z0-9_-]+', template_id):
        raise ValueError('req_data.template_id 仅支持字母、数字、下划线和中划线')

    return template_id


def main(input_parameters, logger):
    try:
        input_parameters = parse_json_data(input_parameters, 'input_parameters')
        if not isinstance(input_parameters, dict):
            raise ValueError('input_parameters 必须是对象或 JSON 对象字符串')

        req_data = input_parameters.get('req_data')
        if req_data is None:
            raise ValueError('input_parameters 中缺少 req_data')

        req_data = parse_json_data(req_data, 'req_data')
        if not isinstance(req_data, dict):
            raise ValueError('req_data 必须是对象或 JSON 对象字符串')

        template_id = validate_template_id(req_data.get('template_id'))
        data = req_data.get('data')
        if data is None:
            raise ValueError('req_data 中缺少 data')
        data = parse_json_data(data, 'req_data.data')

        if not isinstance(data, list) or not data:
            raise ValueError('req_data.data 必须是非空数组')
        if not all(isinstance(item, dict) for item in data):
            raise ValueError('req_data.data 每一项都必须是对象')

        collection_name = f'activity_data_{template_id}'
        collection = db[collection_name]

        result = collection.insert_one(req_data)
        inserted_ids = [str(result.inserted_id)]

        logger.info(f'活动数据写入成功，collection={collection_name}')
        return {
            'data': {
                'status': 'success',
                'message': '活动数据写入成功',
                'collection': collection_name,
                'inserted_count': len(data),
                'inserted_ids': inserted_ids
            }
        }
    except Exception as e:
        logger.error(f'活动数据写入失败，异常信息：{str(e)}')
        print(traceback.format_exc())
        return {'data': {'status': 'failed', 'error': str(e)}}

def execute(input_parameters, hyperparameters, tid, running_environment, logger):
    try:
        return main(input_parameters, logger)
    except Exception as e:
        logger.info(repr(e))
        print(traceback.format_exc())
        return {'data': {'status': 'failed', 'error': str(e)}}
    finally:
        client.close()


if __name__ == '__main__':
    from loguru import logger

    try:
        input_parameters = {}
        main(input_parameters, logger)
    except Exception as e:
        logger.info(repr(e))
        print(traceback.format_exc())
    finally:
        client.close()
