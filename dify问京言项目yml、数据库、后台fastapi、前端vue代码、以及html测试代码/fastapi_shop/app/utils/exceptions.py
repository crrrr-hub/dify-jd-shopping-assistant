"""业务异常定义。"""

from __future__ import annotations

from app.schemas.common import ErrorCode


class BizException(Exception):
    """业务异常，携带 code 与 msg，由全局异常处理器统一转换。"""

    def __init__(self, code: int | ErrorCode, msg: str) -> None:
        self.code = int(code)
        self.msg = msg
        super().__init__(msg)


class ParamException(BizException):
    def __init__(self, msg: str = "参数错误") -> None:
        super().__init__(ErrorCode.PARAM_ERROR, msg)


class DataParseException(BizException):
    def __init__(self, msg: str = "data 解析失败") -> None:
        super().__init__(ErrorCode.DATA_PARSE_ERROR, msg)


class DBConnectException(BizException):
    def __init__(self, msg: str = "数据库连接失败") -> None:
        super().__init__(ErrorCode.DB_CONNECT_ERROR, msg)


class NotFoundException(BizException):
    def __init__(self, msg: str = "资源不存在") -> None:
        super().__init__(ErrorCode.NOT_FOUND, msg)
