from platforms.base import PlatformPublisher
from platforms.cnblogs import CnblogsPublisher
from platforms.wechat import WechatPublisher

REGISTRY = {"cnblogs": CnblogsPublisher, "wechat": WechatPublisher}
