#!/usr/bin/python
# -*- coding: UTF-8 -*-

import os
import sys
import datetime
from loguru import logger
import argparse
import json
import traceback
import plugin_core
import time


#
# PLATFORM RESERVED, DO NOT CHANGE
#
class Result(object):
    def __init__(self, successful: bool = False, payload: dict = None, err_code: int = None, err_message: str = None):
        self.successful = successful
        self.object = payload
        self.err_code = err_code
        self.err_message = err_message


#
# PLATFORM RESERVED, DO NOT CHANGE
#
def transform_object_to_json_and_write_to_file(object: Result, file_path: str, tid: str):
    json_string = json.dumps(object.__dict__, ensure_ascii=False)

    if file_path is not None and len(file_path) > 0:
        if os.path.exists(file_path):
            try:
                with open(file_path, "w", encoding='utf-8') as file:
                    file.write(json_string)
            except PermissionError:
                logger.error(
                    f"fail to write json string {json_string} to file path: {file_path}, permission error")
            except IOError as e:
                logger.error(f"fail to write json string {json_string} to file path: {file_path}, io error",
                             str(e))
        else:
            logger.info(
                f"cannot find the specified {file_path}, ignore to write json string {json_string} to file")
    else:
        logger.info(f"no file path specified, ignore to write json string {json_string} to file")


#
# PLATFORM RESERVED, DO NOT CHANGE
#
def preprocess(input_parameter_file_path: str,
               hyperparameter_file_path: str,
               output_parameter_file_path: str,
               log_file_path: str,
               log_level: str,
               tid: str) -> tuple:
    #
    # input parameters
    #
    result = None
    input_parameters = None
    if input_parameter_file_path is not None and len(input_parameter_file_path) > 0:
        if os.path.exists(input_parameter_file_path):
            try:
                with open(input_parameter_file_path, 'r') as file:
                    file_content = file.read()
                    input_parameters = json.loads(file_content)
            except PermissionError:
                logger.error(
                    f"fail to open input parameter file path: {input_parameter_file_path}, permission error")
                result = Result(successful=False, payload=None, err_code=1000,
                                err_message=f"fail to open input parameter file path: {input_parameter_file_path}, permission error")
            except IOError as e:
                logger.error(f"fail to open input parameter file path: {input_parameter_file_path}, io error",
                             str(e))
                result = Result(successful=False, payload=None, err_code=2000,
                                err_message=f"fail to open input parameter file path: {input_parameter_file_path}, io error")
        else:
            logger.error(f"cannot find input parameter file path: {input_parameter_file_path}")
            result = Result(successful=False, payload=None, err_code=3000,
                            err_message=f"cannot find input parameter file path: {input_parameter_file_path}")

    if result is not None:
        return result, None, None, None, None

    #
    # hyperparameters
    #
    result = None
    hyperparameters = None
    if hyperparameter_file_path is not None and len(hyperparameter_file_path) > 0:
        if os.path.exists(hyperparameter_file_path):
            try:
                with open(hyperparameter_file_path, 'r') as file:
                    file_content = file.read()
                    hyperparameters = json.loads(file_content)
            except PermissionError:
                logger.error(
                    f"fail to open hyperparameter file path: {hyperparameter_file_path}, permission error")
                result = Result(successful=False, payload=None, err_code=1000,
                                err_message=f"fail to open hyperparameter file path: {hyperparameter_file_path}, permission error")
            except IOError as e:
                logger.error(f"fail to open hyperparameter file path: {hyperparameter_file_path}, io error",
                             str(e))
                result = Result(successful=False, payload=None, err_code=2000,
                                err_message=f"fail to open hyperparameter file path: {hyperparameter_file_path}, io error")
        else:
            logger.error(f"cannot find hyperparameter file path: {hyperparameter_file_path}")
            result = Result(successful=False, payload=None, err_code=3000,
                            err_message=f"cannot find hyperparameter file path: {hyperparameter_file_path}")

    if result is not None:
        return result, None, None, None, None

    #
    # output_parameter_file_path
    #
    result = None
    if output_parameter_file_path is not None and len(output_parameter_file_path) > 0:
        if os.path.exists(output_parameter_file_path):
            if not os.access(output_parameter_file_path, os.W_OK):
                logger.error(f"no permission to write file: {output_parameter_file_path}")
                result = Result(successful=False, payload=None, err_code=1000,
                                err_message=f"no permission to write file: {output_parameter_file_path}")
        else:
            try:
                with open(output_parameter_file_path, 'x'):
                    pass
            except PermissionError:
                logger.error(f"fail to create: {log_file_path}, permission error")
                result = Result(successful=False, payload=None, err_code=2000,
                                err_message=f"no permission to write file: {output_parameter_file_path}, permission error")
            except IOError as e:
                logger.error(f"no permission to write file: {output_parameter_file_path}, io error", str(e))
                result = Result(successful=False, payload=None, err_code=2000,
                                err_message=f"fail to open output parameter file path: {output_parameter_file_path}, io error")

    if result is not None:
        return result, None, None, None, None

    #
    # log_file_path
    #
    result = None
    if log_file_path is not None and len(log_file_path) > 0:
        if os.path.exists(log_file_path):
            if not os.access(log_file_path, os.W_OK):
                logger.error(f"no permission to write file: {log_file_path}")
                result = Result(successful=False, payload=None, err_code=1000,
                                err_message=f"no permission to write file: {log_file_path}")
        else:
            try:
                with open(log_file_path, 'x'):
                    pass
            except PermissionError:
                logger.error(f"fail to create: {log_file_path}, permission error")
                result = Result(successful=False, payload=None, err_code=2000,
                                err_message=f"fail to create: {log_file_path}, permission error")
            except IOError as e:
                logger.error(f"fail to create: {log_file_path}, io error", str(e))
                result = Result(successful=False, payload=None, err_code=3000,
                                err_message=f"fail to create: {log_file_path}, io error")

        # logger.add(log_file_path, level=log_level, format="{time} - {level} - {message}")

    if result is not None:
        return result, None, None, None, None

    return result, input_parameters, hyperparameters, output_parameter_file_path, log_file_path


#
# PLATFORM RESERVED, DO NOT CHANGE
#
def coreprocess(input_parameters: dict, hyperparameters: dict, tid: str, running_environment: str) -> tuple:
    result = None
    begin_time_in_seconds = time.time()
    try:
        data = plugin_core.execute(input_parameters, hyperparameters, tid, running_environment, logger)

        end_time_in_seconds = time.time()
        duration_ms = (end_time_in_seconds - begin_time_in_seconds) * 1000
        logger.info(f"coreprocess end(finished)::duration={duration_ms}ms")

        return result, data
    except Exception as e:
        err_message = traceback.print_exc()
        if not err_message:
            err_message = str(e)

        end_time_in_seconds = time.time()
        duration_ms = (end_time_in_seconds - begin_time_in_seconds) * 1000
        logger.error(f"coreprocess end(failed)::duration={duration_ms}ms, message={err_message}")

        result = Result(successful=False, payload=None, err_code=4000, err_message=f"{err_message}")

        return result, None


#
# PLATFORM RESERVED, DO NOT CHANGE
#
def postprocess(data: dict, output_parameter_file_path: str, tid: str):
    result = Result(successful=True, payload=data, err_code=None, err_message=None)
    transform_object_to_json_and_write_to_file(result, output_parameter_file_path, tid)


#
# PLATFORM RESERVED, DO NOT CHANGE
#
if __name__ == "__main__":
    # tracking
    begin_datetime = datetime.datetime.now()

    args_string = ' '.join(sys.argv)
    print(f"raw args: {args_string}")

    #
    # Step 1, extract arguments & default logging
    #
    arg_parser = argparse.ArgumentParser()

    arg_parser.add_argument("--in", dest="input_parameter_file_path", help="Input paramter file path")
    arg_parser.add_argument("--hyper", dest="hyperparameter_file_path", help="Hyperparamter file path")
    arg_parser.add_argument("--out", dest="output_parameter_file_path", help="Output paramter file path")
    arg_parser.add_argument("--logp", dest="log_file_path", help="Log file path")
    arg_parser.add_argument("--logl", dest="log_level", help="Log level")
    arg_parser.add_argument("--env", dest="running_environment", help="Running environment")
    arg_parser.add_argument("--tid", dest="tid", help="tid")

    # exit with status=2 if fail to parse args
    args = arg_parser.parse_args()

    # optional
    input_parameter_file_path = args.input_parameter_file_path
    # optional
    hyperparameter_file_path = args.hyperparameter_file_path
    # optional
    output_parameter_file_path = args.output_parameter_file_path
    # optional
    log_file_path = args.log_file_path
    # optional
    log_level = args.log_level
    # optional
    running_environment = args.running_environment
    # optional
    tid = args.tid

    if log_level is not None and len(log_level) > 0:
        if log_level not in {"TRACE", "DEBUG", "INFO", "SUCCESS", "WARNING", "ERROR", "CRITICAL"}:
            # default log level
            log_level = "INFO"
    else:
        log_level = "INFO"

    log_format = '[{time:YYYY-MM-DD} {time:HH:mm:ss}][{file}:{line}][{level}] -> {message}' + f' <tid: {tid}>'

    # logger.add(sys.stdout, level=log_level, format="{time} - {level} - {message}")
    # logger.add(sys.stderr, level=log_level, format="{time} - {level} - {message}")
    logger.remove()  # remove default logger
    logger.add(sys.stdout, level=log_level, format=log_format)
    logger.add(log_file_path, level=log_level, format=log_format)

    logger.info(f"parsed args: {input_parameter_file_path}, {hyperparameter_file_path}, \
                {output_parameter_file_path}, {log_file_path}, {log_level}, {running_environment}, {tid}")

    #
    # Step 2, preprocessing
    #

    # tracking
    preoprocess_begin_datetime = datetime.datetime.now()

    result, input_parameters, hyperparameters, output_parameter_file_path, log_file_path = \
        preprocess(input_parameter_file_path, hyperparameter_file_path, output_parameter_file_path, log_file_path,
                   log_level, tid)

    # tracking
    preoprocess_end_datetime = datetime.datetime.now()
    preprocess_duration = (preoprocess_end_datetime - preoprocess_begin_datetime).total_seconds()
    formatted_preprocess_duration = "{:.3f}".format(preprocess_duration)
    logger.info(f"preprocess duration: {formatted_preprocess_duration}s")

    if result is None:
        #
        # Step 3, core-processing
        #

        # tracking
        coreprocess_begin_datetime = datetime.datetime.now()

        logger.info(f"coreprocess start >>>\n")
        result, data = coreprocess(input_parameters, hyperparameters, tid, running_environment)
        logger.info(f"coreprocess end <<<\n")

        # tracking
        coreprocess_end_datetime = datetime.datetime.now()
        coreprocess_duration = (coreprocess_end_datetime - coreprocess_begin_datetime).total_seconds()
        formatted_coreprocess_duration = "{:.3f}".format(coreprocess_duration)
        logger.info(f"coreprocess duration: {formatted_coreprocess_duration}s")

        if result is None:
            #
            # Step 5, post-processing
            #

            # tracking
            postprocess_begin_datetime = datetime.datetime.now()

            postprocess(data, output_parameter_file_path, tid)

            # tracking
            postprocess_end_datetime = datetime.datetime.now()
            postprocess_duration = (postprocess_end_datetime - postprocess_begin_datetime).total_seconds()
            formatted_postprocess_duration = "{:.3f}".format(postprocess_duration)
            logger.info(f"postprocess duration: {formatted_postprocess_duration}s")
        else:
            transform_object_to_json_and_write_to_file(result, output_parameter_file_path, tid)
    else:
        transform_object_to_json_and_write_to_file(result, output_parameter_file_path, tid)

    # tracking
    end_datetime = datetime.datetime.now()
    duration = (end_datetime - begin_datetime).total_seconds()
    formatted_duration = "{:.3f}".format(duration)
    logger.info(f"duration: {formatted_duration}s")
