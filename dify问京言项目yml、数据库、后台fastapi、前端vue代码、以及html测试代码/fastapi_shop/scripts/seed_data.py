"""模拟数据生成脚本（默认 4 万条商品）。

针对「智能导购大模型」多轮追问的参数做**全覆盖生成**：
手机(品牌×屏幕尺寸×价格段) / 电脑(笔记本·台式·平板) / 衣服(性别×款式×价格段) …
保证导购每一轮给出的候选选项（如「5英寸-6英寸」「8000-20000元」「男士大衣」）都能查到商品。

用法::

    python scripts/seed_data.py --reset                 # 清空后生成 40000 条
    python scripts/seed_data.py --count 40000           # 生成/补齐到 40000 条
    python scripts/seed_data.py --per-category 5000     # 每个分类 5000 条
    python scripts/seed_data.py --dry-run               # 只生成不写库
    python scripts/seed_data.py --seed 2026             # 固定随机种子

特性：
- 幂等：默认按 title 去重，重复执行不会重复插入；--reset 先清空再写入
- 覆盖式生成：对「品牌 × 关键维度 × 价格段」的笛卡尔积轮询填充，保证无空档
- 性能：SQLAlchemy Core executemany 批量写入
- 图片：直接写入「远程可访问」的图片地址（小米商城 CDN / Unsplash CDN），不下载文件
- 末尾自带「导购场景自检」，打印各轮追问参数的命中数
"""

from __future__ import annotations

import argparse
import itertools
import math
import random
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

# 允许 `python scripts/seed_data.py` 直接运行
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from sqlalchemy import delete, func, insert, select, text  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.models.category import Category  # noqa: E402
from app.models.product import Product  # noqa: E402

# ==================================================================
# 图片地址池（全部为远程可直接访问的地址，不下载）
# 1) 小米商城官方 CDN（从 www.mi.com/shop 采集并逐一校验 HTTP 200）
# 2) Unsplash CDN（按品类挑选的真实商品照片）
# ==================================================================
MI_PHONE = [
    "https://cdn.cnbj0.fds.api.mi-img.com/b2c-mimall-media/e9e248c899fd895c9267f494ea1aaebf.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/0130f299091fff0d471720d9a6d3319f.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/042f6a43c7fa9da0138d4e2a14d8f94e.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/0f7286d3d4c244d5b5cc57ad234ed722.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/1612c93ad4756215774a0dbec7a81bb2.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/1764abb00c8d5b47eb6bba11280be9de.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/1f2a72067179b608c61d4ca9aa1d9454.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/20acbd91a96081268f6420ab89d17bb7.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/21429638bdd453e8c1cb5c357ff4835b.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/2575b000926de41a7972bf6c3248dce3.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/2705ad0c89bebc151a7dc480c77f64e4.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/2885b74606bb891355fc174a810693a4.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/29988a560b7d8982bad4ad07d2688b1c.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/2f5aea75cb8c5fc3aeeec320b6e3748f.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/3a3194b552f65596556340f544d2f673.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/3b6a47f33993a59ff3a5c1112d484eed.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/4c88499fe66e8661b0fa9c1c629757f0.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/4d17e6351112eb6138efbcd72a0b7508.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/4d60f663bf00221bb92501c36a0f51cb.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/5a274a6d7848f625214239386a23f27a.png",
]

MI_TABLET = [
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/5a5e6c80a3a26c5968f6a5b82442f6e2.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/5daddaa651568673e87eaf7c15ebd1cb.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/5e3d6d4d70c0c6d098cf80842d301354.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/6a405ee407b561fab698a3926ee01c63.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/6cb309bfab923dd888a569e1b62e44ba.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/74f5975a77c6d9fcf67e294c47561994.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/811a6553535c535848fe9cc50827e603.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/81f833a72b840274af1cf5931fb516f8.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/881824521b133c03e89a5e2fc2c1ef98.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/88642b7abd98604c65434c8bd4359181.png",
]

MI_LAPTOP = [
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/8d92ee96acce2f2903682294120d8047.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/8f65a14f53247e1d568ae41c52c62d76.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/997437976ec4b26531dd9e24e764d098.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/9e62c33ac271e7a2623440198babad83.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/a38cbd694c0def2f10573ef5e201bf3f.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/a3a425ba2f4214175e87de66c1e12948.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/a706bf4911331f571412b04e7e05e870.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/a8cc8ccb1c0e8cc58d96b7ec00df6634.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/adce4500b997efaf6e3ff8e8150215f4.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/b5de7ae24c438974939453553420f1a0.png",
]

MI_APPLIANCE = [
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/b5e7b8356420596e2116ca901e11cb7b.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/b6380a8e45f350049e4b26188ab6911e.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/b63bdfaaa06deb5f9e7247e2f285fb29.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/bb1e375d2beca06b684650de635520df.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/bdd9d216b401933efaa304b64901c087.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/bffd9d1728d8ea17bb48a074b7fbdfce.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/c06730d1d2b34f09a7ee31c9b7559650.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/c1edfff66fb2a94e8410a7df50b15782.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/c4c4b75ff0d7db211a63e779ff942ad1.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/c7edddf1d39292f40c39f01f100f2104.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/d13eee83c8e9487256ad14befc4f7d46.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/d791f9e0738f976ab66cfc624ed732b8.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/d91391228f607c6a256e17a70f20623e.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/d96feb0267ddea24666b32a28984a83b.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/e31b35ddb5d2f69def46456ac21df36b.png",
]

MI_WATCH = [
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/e572a5faf66af872ede51445bc52a125.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/ed1079cd5be8b6ed28538cb3ff3ffd47.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/f0869c31f34e09e771b5043b016ac85d.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/f2f6dc3390194b9e65e287e038d90a98.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/f6ae2a9be0012e6ee477b6aed44c88a3.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/f9f33105cfcecd07bc6ccb8fe545db86.png",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/f9f6b78a4e55001a0dffed85c099bfb0.jpg",
    "https://cdn.cnbj1.fds.api.mi-img.com/mi-mall/fcd7ed9cb0530498ead7d6cbbb48f5cb.png",
    "https://cdn.cnbj0.fds.api.mi-img.com/b2c-shopapi-pms/pms_1605536123.55818348.jpg",
    "https://cdn.cnbj0.fds.api.mi-img.com/b2c-shopapi-pms/pms_1656418637.39296454.jpg",
    "https://cdn.cnbj0.fds.api.mi-img.com/b2c-shopapi-pms/pms_1664285178.54196051.jpg",
]

UNS = "https://images.unsplash.com/photo-{pid}?auto=format&fit=crop&w=600&h=600&q=80"

UNSPLASH_POOL = {
    "手机": [
        "1511707171634-5f897ff02aa9", "1592750475338-74b7b21085ab",
        "1580910051074-3eb694886505", "1567581935884-3349723552ca",
        "1523206489230-c012c64b2b48", "1601784551446-20c9e07cdbdb",
        "1616348436168-de43ad0db179", "1574944985070-8f3ebc6b79d2",
    ],
    "笔记本": [
        "1496181133206-80ce9b88a853", "1517336714731-489689fd1ca8",
        "1541807084-5c52b6b3adef", "1588872657578-7efd1f1555ed",
        "1525547719571-a2d4ac8945e2", "1611186871348-b1ce696e52c9",
        "1484788984921-03950022c9ef",
    ],
    "台式电脑": [
        "1587836374828-4dbafa94cf0e", "1593642632823-8f785ba67e45",
        "1547082299-de196ea013d6", "1591405351990-4726e331f141",
        "1518770660439-4636190af475",
    ],
    "衣服": [
        "1596755094514-f87e34085b2c", "1521572163474-6864f9cf17ab",
        "1576566588028-4147f3842f27", "1503341504253-dff4815485f1",
        "1583743814966-8936f5b7be1a", "1622445275576-721325763afe",
    ],
    "T恤": [
        "1521572163474-6864f9cf17ab", "1576566588028-4147f3842f27",
        "1503341504253-dff4815485f1", "1583743814966-8936f5b7be1a",
        "1622445275576-721325763afe", "1596755094514-f87e34085b2c",
    ],
    "鞋": [
        "1542291026-7eec264c27ff", "1549298916-b41d501d3772",
        "1595950653106-6c9ebd614d3a", "1600185365926-3a2ce3cdb9eb",
        "1608231387042-66d1773070a5", "1552346154-21d32810aba3",
    ],
    "家电": [
        "1571175443880-49e1d25b2bc5", "1556909212-d5b604d0c90d",
        "1585659722983-3a675dabf23d", "1626806787461-102c1bfaaea1",
        "1584622650111-993a426fbf0a", "1581092160562-40aa08e78837",
    ],
    "文具": [
        "1583485088034-697b5bc54ccd", "1456735190827-d1262f71b8a3",
        "1568205612837-017257d2310a", "1517842645767-c639042777db",
        "1531346878377-a5be20888e57",
    ],
    "箱包": [
        "1553062407-98eeb64c6a62", "1548036328-c9fa89d128fa",
        "1584917865442-de89df76afd3", "1591561954557-26941169b49e",
        "1547949003-9792a18a2601", "1566150905458-1bf1fc113f0d",
    ],
    "食品": [
        "1504674900247-0877df9cc836", "1567620905732-2d1ec7ab7445",
        "1512621776951-a57141f2eefd", "1490645935967-10de6ba17061",
        "1546069901-ba9599a7e63c", "1498837167922-ddd27525d352",
    ],
    "平板电脑": [
        "1544244015-0df4b3ffc6b0", "1561154464-82e9adf32764",
        "1585790050230-5dd28404ccb9", "1542751110-97427bbecf20",
    ],
    "智能手表": [
        "1523275335684-37898b6baf30", "1546868871-7041f2a55e12",
        "1579586337278-3befd40fd17a", "1508685096489-7aacd43bd3b1",
    ],
}

MI_EXTRA: dict[str, list[str]] = {
    "手机": MI_PHONE,
    "平板电脑": MI_TABLET,
    "笔记本": MI_LAPTOP,
    "台式电脑": MI_LAPTOP[:6],
    "家电": MI_APPLIANCE,
    "智能手表": MI_WATCH,
    "箱包": MI_PHONE[:5],
}


def build_image_pool(cat_name: str) -> list[str]:
    """每个分类的图片地址池 = 官方 CDN 图 + 品类实拍图。"""
    pool: list[str] = list(MI_EXTRA.get(cat_name, []))
    pool += [UNS.format(pid=pid) for pid in UNSPLASH_POOL.get(cat_name, [])]
    if not pool:
        pool = [UNS.format(pid=pid) for pid in UNSPLASH_POOL["食品"]]
    return pool


# ==================================================================
# 分类定义
# ------------------------------------------------------------------
# id 对照：1手机 2笔记本 3T恤 4鞋 5家电 6文具 7箱包 8食品
#          9平板电脑 10智能手表 11台式电脑 12衣服
# dims        ：必须「全覆盖」的关键维度（导购大模型会逐轮追问这些参数）
# price_buckets：价格段，与导购给出的预算选项对齐
# ==================================================================
CATEGORIES: list[dict[str, Any]] = [
    {
        "id": 1,
        "name": "手机",
        "brands": ["小米", "华为", "苹果", "荣耀", "OPPO", "vivo", "三星", "一加", "realme", "红米"],
        "series": ["Note", "K", "Mate", "Pura", "nova", "Find", "Reno", "Ace", "A", "S", "Neo", "Magic"],
        "dims": [
            ("size", ["5英寸", "5.5英寸", "6英寸", "6.5英寸", "6.7英寸", "6.8英寸"]),
        ],
        "price_buckets": [(999, 2000), (2000, 3000), (3000, 5000), (5000, 8000), (8000, 20000)],
        "attrs": {
            "ram": ["6GB", "8GB", "12GB", "16GB"],
            "rom": ["128GB", "256GB", "512GB", "1TB"],
            "os": ["Android", "HarmonyOS", "iOS"],
            "color": ["黑色", "白色", "蓝色", "绿色", "紫色", "钛金属"],
            "batteryLife": ["4000mAh", "4500mAh", "5000mAh", "5500mAh"],
            "refreshRate": ["60Hz", "90Hz", "120Hz", "144Hz"],
            "resolution": ["1080P", "1.5K", "2K"],
            "wirelessCharge": ["支持", "不支持"],
        },
        "title_keys": ["ram", "rom", "size", "color"],
    },
    {
        "id": 2,
        "name": "笔记本",
        "brands": ["联想", "华为", "神州", "苹果", "戴尔", "惠普", "华硕", "小米", "宏碁", "机械革命", "微星"],
        "series": ["ThinkBook", "小新", "拯救者", "XPS", "战66", "MateBook", "MacBook", "RedmiBook", "无畏", "幻16", "战神"],
        "dims": [
            ("size", ["13英寸", "14英寸", "15英寸", "16英寸", "17英寸"]),
        ],
        "price_buckets": [(2000, 3000), (3000, 5000), (5000, 8000), (8000, 20000)],
        "attrs": {
            "ram": ["8GB", "16GB", "32GB", "64GB"],
            "rom": ["256GB", "512GB", "1TB", "2TB"],
            "processor": ["i5", "i7", "i9", "R5", "R7", "M2", "M3", "Ultra 5", "Ultra 7"],
            "weight": ["1.2kg", "1.4kg", "1.5kg", "1.8kg", "2.1kg", "2.5kg"],
            "graphicsCard": ["集成显卡", "RTX 3050", "RTX 4060", "RTX 4070", "RTX 4080"],
            "resolution": ["1920x1080", "2560x1600", "2880x1800", "3840x2400"],
            "batteryLife": ["8小时", "10小时", "12小时", "15小时"],
        },
        "title_keys": ["size", "processor", "ram", "rom"],
    },
    {
        "id": 3,
        "name": "T恤",
        "brands": ["优衣库", "耐克", "阿迪达斯", "李宁", "安踏", "太平鸟", "森马", "海澜之家"],
        "series": ["基础款", "经典款", "印花款", "宽松款", "修身款", "速干款", "联名款"],
        "dims": [
            ("targetGroup", ["男士", "女士", "儿童"]),
            ("type", ["T恤", "短袖", "POLO", "背心"]),
        ],
        "price_buckets": [(19, 100), (100, 300), (300, 600)],
        "attrs": {
            "color": ["黑色", "白色", "藏青", "灰色", "军绿", "米白"],
            "material": ["纯棉", "莫代尔", "冰丝", "涤纶", "亚麻"],
            "size": ["S", "M", "L", "XL", "XXL", "XXXL"],
            "season": ["春季", "夏季", "秋季", "冬季", "四季"],
            "style": ["宽松", "修身", "直筒", "圆领", "V领"],
        },
        "title_keys": ["type", "targetGroup", "color", "size"],
    },
    {
        "id": 4,
        "name": "鞋",
        "brands": ["耐克", "阿迪达斯", "李宁", "安踏", "新百伦", "匹克", "亚瑟士", "斯凯奇"],
        "series": ["跑鞋", "板鞋", "老爹鞋", "篮球鞋", "帆布鞋", "休闲鞋", "训练鞋", "登山鞋"],
        "dims": [
            ("size", ["36", "37", "38", "39", "40", "41", "42", "43", "44", "45"]),
        ],
        "price_buckets": [(99, 200), (200, 500), (500, 1000), (1000, 2000)],
        "attrs": {
            "color": ["黑色", "白色", "灰色", "蓝色", "红色", "米色"],
            "material": ["真皮", "网面", "帆布", "超纤", "编织"],
            "soleMaterial": ["橡胶", "EVA", "TPR", "聚氨酯"],
            "heelHeight": ["平底", "3cm", "5cm", "8cm"],
            "season": ["春季", "夏季", "秋季", "冬季", "四季"],
            "occasion": ["运动", "休闲", "商务", "跑步", "篮球"],
        },
        "title_keys": ["color", "material", "size"],
    },
    {
        "id": 5,
        "name": "家电",
        "brands": ["美的", "格力", "海尔", "小米", "老板", "方太", "戴森", "松下", "九阳", "苏泊尔"],
        "series": ["悦风", "冷静星", "云锦", "洗烘一体", "破壁机", "无叶风扇", "除螨仪", "静音款"],
        "dims": [
            ("type", ["空调", "冰箱", "洗衣机", "吸尘器", "电饭煲", "热水器", "油烟机", "扫地机器人"]),
        ],
        "price_buckets": [(199, 1000), (1000, 3000), (3000, 6000), (6000, 15000)],
        "attrs": {
            "capacity": ["1.5匹", "2匹", "3匹", "10L", "20L", "30L", "50L", "400L", "500L"],
            "energyEfficiency": ["一级能效", "二级能效", "三级能效"],
            "width": ["40cm", "50cm", "60cm", "70cm", "90cm"],
            "height": ["30cm", "50cm", "80cm", "150cm", "180cm"],
            "depth": ["30cm", "45cm", "60cm", "70cm"],
            "wirelessCharge": ["支持", "不支持"],
        },
        "title_keys": ["type", "capacity", "energyEfficiency"],
    },
    {
        "id": 6,
        "name": "文具",
        "brands": ["晨光", "得力", "齐心", "中华", "马利", "百乐", "斑马", "三菱"],
        "series": ["简约款", "考试装", "办公装", "礼盒装", "大容量", "专业款"],
        "dims": [
            ("type", ["中性笔", "铅笔", "笔记本", "文件夹", "订书机", "橡皮", "尺子", "马克笔"]),
        ],
        "price_buckets": [(5, 20), (20, 60), (60, 200)],
        "attrs": {
            "color": ["黑色", "蓝色", "红色", "绿色", "多彩"],
            "material": ["塑料", "金属", "纸", "竹木", "皮革"],
            "purpose": ["办公", "学生", "绘画", "会议", "考试"],
            "isNew": ["是", "否"],
        },
        "title_keys": ["type", "color", "material"],
    },
    {
        "id": 7,
        "name": "箱包",
        "brands": ["小米", "新秀丽", "外交官", "途明", "美旅", "90分", "卡拉羊", "瑞士军刀"],
        "series": ["商务款", "旅行款", "通勤款", "轻便款", "大容量", "抗压款"],
        "dims": [
            ("style", ["双肩包", "单肩包", "拉杆箱", "手提包", "腰包"]),
            ("size", ["14寸", "16寸", "20寸", "24寸", "28寸", "均码"]),
        ],
        "price_buckets": [(99, 300), (300, 800), (800, 2000)],
        "attrs": {
            "color": ["黑色", "灰色", "藏青", "棕色", "银色"],
            "material": ["尼龙", "牛津布", "真皮", "PU", "ABS", "PC"],
            "occasion": ["通勤", "旅行", "商务", "校园", "户外"],
            "targetGroup": ["男士", "女士", "学生", "商务人士"],
        },
        "title_keys": ["style", "size", "material"],
    },
    {
        "id": 8,
        "name": "食品",
        "brands": ["三只松鼠", "良品铺子", "百草味", "洽洽", "蒙牛", "伊利", "五芳斋", "中粮"],
        "series": ["每日坚果", "混合装", "家庭装", "分享装", "礼盒装", "原味系列"],
        "dims": [
            ("type", ["坚果", "饼干", "糖果", "牛奶", "茶饮", "糕点", "腊味", "速食"]),
        ],
        "price_buckets": [(9, 50), (50, 150), (150, 400)],
        "attrs": {
            "origin": ["中国", "新西兰", "澳大利亚", "巴西", "泰国", "智利"],
            "weight": ["200g", "500g", "1kg", "2kg", "5kg"],
            "specialFeatures": ["无糖", "有机", "低脂", "高钙", "手工", "原味"],
        },
        "title_keys": ["type", "weight", "specialFeatures"],
    },
    {
        "id": 9,
        "name": "平板电脑",
        "brands": ["苹果", "小米", "华为", "荣耀", "联想", "三星", "OPPO"],
        "series": ["Pad", "MatePad", "Tab", "平板", "Pro", "Air", "Mini"],
        "dims": [
            ("size", ["8.7英寸", "10.9英寸", "11英寸", "12.6英寸", "13英寸"]),
        ],
        "price_buckets": [(1000, 2000), (2000, 3000), (3000, 5000), (5000, 9000)],
        "attrs": {
            "ram": ["6GB", "8GB", "12GB", "16GB"],
            "rom": ["128GB", "256GB", "512GB", "1TB"],
            "resolution": ["1920x1200", "2560x1600", "2800x1840", "2732x2048"],
            "color": ["深空灰", "银色", "蓝色", "绿色", "紫色"],
            "batteryLife": ["6000mAh", "7200mAh", "8840mAh", "10000mAh"],
            "stylusSupport": ["支持", "不支持"],
        },
        "title_keys": ["size", "ram", "rom", "color"],
    },
    {
        "id": 10,
        "name": "智能手表",
        "brands": ["苹果", "华为", "小米", "荣耀", "佳明", "华米", "三星", "OPPO"],
        "series": ["Watch", "手环", "GT", "Pro", "运动版", "经典版"],
        "dims": [],
        "price_buckets": [(200, 500), (500, 1500), (1500, 4000)],
        "attrs": {
            "color": ["黑色", "银色", "金色", "星光色", "蓝色"],
            "batteryLife": ["7天", "14天", "18天", "21天"],
            "resolution": ["390x450", "466x466", "450x450", "368x448"],
            "weight": ["26g", "32g", "45g", "52g"],
            "wirelessCharge": ["支持", "不支持"],
            "specialFeatures": ["血氧监测", "心率监测", "GPS", "NFC", "防水", "睡眠监测"],
        },
        "title_keys": ["color", "batteryLife", "specialFeatures"],
    },
    {
        "id": 11,
        "name": "台式电脑",
        "brands": ["联想", "戴尔", "惠普", "华硕", "神州", "攀升", "宁美", "雷神", "机械革命", "苹果"],
        "series": ["拯救者", "天逸", "灵越", "暗影精灵", "战神", "武极", "海皇戟", "Mac"],
        "dims": [
            ("type", ["游戏主机", "商务主机", "一体机", "迷你主机", "工作站"]),
        ],
        "price_buckets": [(2000, 3000), (3000, 5000), (5000, 8000), (8000, 20000)],
        "attrs": {
            "ram": ["8GB", "16GB", "32GB", "64GB"],
            "rom": ["512GB", "1TB", "2TB", "4TB"],
            "processor": ["i5", "i7", "i9", "R5", "R7", "Ultra 5", "Ultra 7"],
            "graphicsCard": ["集成显卡", "RTX 3050", "RTX 4060", "RTX 4070", "RTX 4080"],
            "resolution": ["1920x1080", "2560x1440", "3840x2160"],
            "color": ["黑色", "白色", "银色"],
        },
        "title_keys": ["type", "processor", "ram", "rom"],
    },
    {
        "id": 12,
        "name": "衣服",
        "brands": ["优衣库", "海澜之家", "太平鸟", "森马", "杰克琼斯", "波司登", "雅戈尔", "七匹狼", "劲霸", "马克华菲"],
        "series": ["经典款", "通勤款", "休闲款", "保暖款", "防风款", "oversize", "修身款"],
        "dims": [
            ("targetGroup", ["男士", "女士", "儿童"]),
            ("type", ["衬衫", "毛衣", "卫衣", "夹克", "风衣", "大衣", "羽绒服", "西服"]),
        ],
        "price_buckets": [(10, 100), (100, 500), (500, 1000), (1000, 2000), (2000, 10000)],
        "attrs": {
            "color": ["黑色", "白色", "藏青", "灰色", "驼色", "军绿", "酒红"],
            "material": ["纯棉", "羊毛", "聚酯纤维", "羽绒", "亚麻", "混纺"],
            "size": ["S", "M", "L", "XL", "XXL", "XXXL"],
            "season": ["春季", "夏季", "秋季", "冬季", "四季"],
            "style": ["宽松", "修身", "直筒", "短款", "长款"],
        },
        "title_keys": ["type", "targetGroup", "color", "size"],
    },
]

# 分类关键词 → 分类ID（供描述文本使用）
CATEGORY_ID = {cat["name"]: cat["id"] for cat in CATEGORIES}

VARIANT_SUFFIXES = [
    "官方标配", "全网通", "旗舰版", "2026新款", "礼盒装",
    "标准版", "限定版", "升级版", "经典款", "高配版",
]

PRICE_TAILS = [0.0, 0.9, 9.0]


# ==================================================================
# 生成逻辑
# ==================================================================
def random_price(bucket: tuple[float, float], rng: random.Random) -> float:
    """在价格段内取值，并保留 .00 / .90 / .99 的电商常见尾数。"""
    low, high = bucket
    value = rng.uniform(low, high)
    if rng.random() < 0.4:
        value = math.floor(value) + rng.choice(PRICE_TAILS)
    value = min(max(value, low), high)
    return round(value, 2)


def build_coverage(cat: dict[str, Any]) -> tuple[list[str], list[tuple[Any, ...]]]:
    """构造「品牌 × 关键维度 × 价格段」的全组合，用于轮询填充保证无空档。"""
    dim_names: list[str] = ["brand"]
    dim_values: list[list[Any]] = [list(cat["brands"])]
    for name, values in cat["dims"]:
        dim_names.append(name)
        dim_values.append(list(values))
    dim_names.append("price")
    dim_values.append(list(cat["price_buckets"]))
    return dim_names, list(itertools.product(*dim_values))


def build_attrs(cat: dict[str, Any], combo: dict[str, Any], rng: random.Random) -> dict[str, Any]:
    """随机填充非关键维度，并写入本组合的关键维度取值。"""
    attrs: dict[str, Any] = {
        key: rng.choice(values) for key, values in cat["attrs"].items()
    }
    for name, value in combo.items():
        if name in ("brand", "price"):
            continue
        attrs[name] = value
    return attrs


def build_title(cat: dict[str, Any], combo: dict[str, Any], attrs: dict[str, Any], rng: random.Random) -> str:
    """品牌 + 分类 + 关键属性 + 型号，如「小米手机 Note12 8GB+256GB 6.7英寸 黑色」。"""
    brand = combo["brand"]
    model = f"{rng.choice(cat['series'])}{rng.randint(1, 99)}"

    keys = list(cat["title_keys"])
    parts: list[str] = []
    if "ram" in keys and "rom" in keys:
        parts.append(f"{attrs.get('ram', '')}+{attrs.get('rom', '')}")
        keys = [k for k in keys if k not in ("ram", "rom")]
    for key in keys:
        value = attrs.get(key)
        if value is not None and value not in parts:
            parts.append(str(value))

    title = f"{brand}{cat['name']} {model} {' '.join(str(p) for p in parts)}"
    return " ".join(title.split())


def build_description(cat: dict[str, Any], combo: dict[str, Any], attrs: dict[str, Any], title: str) -> str:
    attr_text = "、".join(f"{k}={v}" for k, v in attrs.items())
    return (
        f"{title}。品牌：{combo['brand']}，分类：{cat['name']}，"
        f"所属类目ID：{cat['id']}。参数：{attr_text}。"
    )


def generate_products(
    per_category: dict[int, int],
    rng: random.Random,
    existing_titles: set[str],
) -> list[dict[str, Any]]:
    """生成商品数据行（覆盖式：每个组合至少出现一次）。"""
    rows: list[dict[str, Any]] = []
    now = datetime.now()

    for cat in CATEGORIES:
        target = per_category.get(cat["id"], 0)
        if target <= 0:
            continue

        dim_names, combos = build_coverage(cat)
        pool = build_image_pool(cat["name"])
        created = 0
        attempts = 0
        max_attempts = target * 30 + 2000

        while created < target and attempts < max_attempts:
            attempts += 1
            raw_combo = combos[created % len(combos)]
            combo = dict(zip(dim_names, raw_combo))
            attrs = build_attrs(cat, combo, rng)
            title = build_title(cat, combo, attrs, rng)

            if title in existing_titles:
                suffix = rng.choice(VARIANT_SUFFIXES)
                candidate = f"{title} {suffix}"
                if candidate in existing_titles:
                    candidate = f"{title} {suffix}{rng.randint(100, 999)}"
                if candidate in existing_titles:
                    continue
                title = candidate

            existing_titles.add(title)

            # 每个分类前 60 条保证为热销（sales > 5000）
            sales = rng.randint(5001, 10000) if created < 60 else rng.randint(0, 10000)

            # 约 3% 下架商品，用于验证 status 过滤
            status = 0 if rng.random() < 0.03 else 1

            created_at = now - timedelta(
                days=rng.randint(0, 364),
                hours=rng.randint(0, 23),
                minutes=rng.randint(0, 59),
                seconds=rng.randint(0, 59),
            )

            rows.append(
                {
                    "category_id": cat["id"],
                    "title": title,
                    "brand": combo["brand"],
                    "price": random_price(combo["price"], rng),
                    "image": rng.choice(pool),
                    "description": build_description(cat, combo, attrs, title),
                    "sales": sales,
                    "attrs": attrs,
                    "status": status,
                    "created_at": created_at,
                }
            )
            created += 1

    rng.shuffle(rows)
    return rows


# ==================================================================
# 入库
# ==================================================================
def ensure_schema(reset: bool) -> None:
    """建库建表；reset 时清空数据并把自增 ID 归零。"""
    Base.metadata.create_all(bind=engine)
    if reset:
        with SessionLocal() as db:
            db.execute(delete(Product))
            db.execute(delete(Category))
            db.execute(text("ALTER TABLE product AUTO_INCREMENT = 1"))
            db.execute(text("ALTER TABLE category AUTO_INCREMENT = 1"))
            db.commit()


def sync_categories() -> int:
    """写入 / 补齐分类表（含更新 name）。"""
    with SessionLocal() as db:
        existing = {cid: name for cid, name in db.execute(select(Category.id, Category.name)).all()}
        payload = []
        for cat in CATEGORIES:
            if cat["id"] not in existing:
                payload.append({"id": cat["id"], "name": cat["name"]})
            elif existing[cat["id"]] != cat["name"]:
                db.execute(
                    text("UPDATE category SET name = :name WHERE id = :cid"),
                    {"name": cat["name"], "cid": cat["id"]},
                )
        if payload:
            db.execute(insert(Category), payload)
        db.commit()
        return len(payload)


def load_existing_titles() -> set[str]:
    with SessionLocal() as db:
        return {title for (title,) in db.execute(select(Product.title)).all()}


def insert_products(rows: list[dict[str, Any]], batch_size: int) -> int:
    """批量写入商品，返回实际插入条数。"""
    if not rows:
        return 0
    inserted = 0
    with SessionLocal() as db:
        for start in range(0, len(rows), batch_size):
            chunk = rows[start : start + batch_size]
            db.execute(insert(Product), chunk)
            db.commit()
            inserted += len(chunk)
            print(f"    已写入 {inserted}/{len(rows)} 条 ...")
    return inserted


# ==================================================================
# 导购大模型场景自检
# ==================================================================
GUIDE_SCENARIOS: list[tuple[str, str, dict[str, Any]]] = [
    ("手机", "第1轮：问品牌", {"productName": "手机", "attrs": {}}),
    ("手机 + 5寸", "尺寸写法「寸」", {"productName": "手机", "attrs": {"size": "5寸"}}),
    ("手机 + 5英寸-6英寸", "第2轮：屏幕尺寸", {"productName": "手机", "attrs": {"size": "5英寸-6英寸"}}),
    ("手机 + 6英寸-7英寸", "第2轮：屏幕尺寸", {"productName": "手机", "attrs": {"size": "6英寸-7英寸"}}),
    ("苹果手机", "第1轮选品牌", {"productName": "苹果手机", "attrs": {}}),
    ("手机 + 苹果", "第1轮选品牌", {"productName": "手机", "attrs": {"brand": "苹果"}}),
    ("手机+苹果+5英寸-6英寸", "第2轮选尺寸", {"productName": "手机", "attrs": {"brand": "苹果", "size": "5英寸-6英寸"}}),
    ("手机+苹果+5-6英寸+5000-8000", "第3轮选预算", {"productName": "手机", "attrs": {"brand": "苹果", "size": "5英寸-6英寸", "price": "5000-8000"}}),
    ("手机+苹果+尺寸+8000-20000", "第3轮高预算", {"productName": "手机", "attrs": {"brand": "苹果", "size": "6英寸-7英寸", "price": "8000-20000"}}),
    ("电脑", "第1轮：问款式", {"productName": "电脑", "attrs": {}}),
    ("电脑 笔记本电脑", "第1轮选款式", {"productName": "电脑 笔记本电脑", "attrs": {}}),
    ("电脑 笔记本电脑 联想", "第2轮选品牌", {"productName": "电脑 笔记本电脑 联想", "attrs": {"brand": "联想"}}),
    ("笔记本+联想+14英寸", "第3轮选尺寸", {"productName": "笔记本电脑", "attrs": {"brand": "联想", "size": "14英寸"}}),
    ("笔记本+联想+14英寸+2000-3000", "第4轮选预算", {"productName": "笔记本电脑", "attrs": {"brand": "联想", "size": "14英寸", "price": "2000-3000"}}),
    ("笔记本+神州+15英寸+3000-5000", "品牌神州", {"productName": "笔记本", "attrs": {"brand": "神州", "size": "15英寸", "price": "3000-5000"}}),
    ("台式电脑", "第1轮选款式", {"productName": "台式电脑", "attrs": {}}),
    ("平板电脑", "第1轮选款式", {"productName": "平板电脑", "attrs": {}}),
    ("衣服", "第1轮：问性别", {"productName": "衣服", "attrs": {}}),
    ("衣服 + 男士", "第1轮选性别", {"productName": "衣服", "attrs": {"targetGroup": "男士"}}),
    ("衣服+男士+大衣", "第2轮选款式", {"productName": "衣服", "attrs": {"targetGroup": "男士", "type": "大衣"}}),
    ("衣服+男士+大衣+100-500", "第3轮选预算", {"productName": "衣服", "attrs": {"targetGroup": "男士", "type": "大衣", "price": "100-500"}}),
    ("衣服+女士+羽绒服+500-1000", "女士羽绒服", {"productName": "衣服", "attrs": {"targetGroup": "女士", "type": "羽绒服", "price": "500-1000"}}),
    ("衣服+儿童+卫衣+10-100", "儿童卫衣", {"productName": "衣服", "attrs": {"targetGroup": "儿童", "type": "卫衣", "price": "10-100"}}),
    ("T恤 + 黑色 + L", "T恤 + 颜色尺码", {"productName": "T恤", "attrs": {"color": "黑色", "size": "L"}}),
    ("运动鞋 + 42", "运动鞋 42 码", {"productName": "运动鞋", "attrs": {"size": "42"}}),
]


def verify_guide_scenarios() -> None:
    """跑一遍导购大模型的多轮追问场景，打印命中数（缺失即说明有数据空档）。"""
    from app.services import product_service

    print("-" * 78)
    print("导购大模型场景自检（命中 total / 返回条数）：")
    print("-" * 78)
    empty: list[str] = []
    with SessionLocal() as db:
        for label, note, data in GUIDE_SCENARIOS:
            rows, total, _ = product_service.build_query(db, data)
            flag = "OK  " if total else "EMPTY"
            if not total:
                empty.append(label)
            sample = f"  例：{rows[0].title}" if rows else ""
            print(f"  [{flag}] {label:<34} total={total:<6} 返回={len(rows):<3}{note}{sample}")
    print("-" * 78)
    if empty:
        print(f"存在空档场景 {len(empty)} 个：{', '.join(empty)}")
    else:
        print(f"全部 {len(GUIDE_SCENARIOS)} 个导购场景均有数据")


def print_stats() -> None:
    with SessionLocal() as db:
        total = int(db.scalar(select(func.count()).select_from(Product)) or 0)
        hot = int(db.scalar(select(func.count()).select_from(Product).where(Product.sales > 5000)) or 0)
        on_shelf = int(db.scalar(select(func.count()).select_from(Product).where(Product.status == 1)) or 0)
        per_cat = db.execute(
            select(Category.id, Category.name, func.count(Product.id))
            .join(Product, Product.category_id == Category.id)
            .group_by(Category.id, Category.name)
            .order_by(Category.id)
        ).all()

    print("-" * 78)
    print(f"商品总数：{total} 条（上架 {on_shelf} 条，下架 {total - on_shelf} 条）")
    print(f"热销商品（sales > 5000）：{hot} 条")
    for _cid, name, count in per_cat:
        print(f"  - {name:<8} {count} 条")
    print("-" * 78)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="京东问京言 —— 模拟商品数据生成脚本")
    parser.add_argument("--count", type=int, default=40000, help="商品总条数，默认 40000")
    parser.add_argument("--per-category", type=int, default=0, help="每个分类条数（设置后覆盖 --count）")
    parser.add_argument("--reset", action="store_true", help="先清空 product / category 再写入")
    parser.add_argument("--batch-size", type=int, default=1000, help="批量写入大小，默认 1000")
    parser.add_argument("--seed", type=int, default=None, help="随机种子，便于复现")
    parser.add_argument("--dry-run", action="store_true", help="只生成不写库")
    parser.add_argument("--no-verify", action="store_true", help="跳过导购场景自检")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    started = time.time()
    rng = random.Random(args.seed)

    print("=" * 78)
    print("京东问京言 —— 模拟数据生成（覆盖式：导购多轮追问参数全量有货）")
    print("=" * 78)

    if args.per_category > 0:
        per_category = {cat["id"]: args.per_category for cat in CATEGORIES}
        target_total = args.per_category * len(CATEGORIES)
    else:
        base, remainder = divmod(max(0, args.count), len(CATEGORIES))
        per_category = {
            cat["id"]: base + (1 if index < remainder else 0)
            for index, cat in enumerate(CATEGORIES)
        }
        target_total = max(0, args.count)

    print(f"目标总量：{target_total} 条，分类数：{len(CATEGORIES)}")
    for cat in CATEGORIES:
        _names, combos = build_coverage(cat)
        print(f"  - {cat['name']:<8} {per_category[cat['id']]:<6} 条   关键组合数={len(combos)}")

    # dry-run：只生成不写库
    if args.dry_run:
        print("开始生成数据（dry-run，不写库）...")
        rows = generate_products(per_category, rng, set())
        print(f"生成完成：{len(rows)} 条")
        print("样例数据（前 2 条）：")
        for row in rows[:2]:
            print("   ", row)
        print(f"耗时 {time.time() - started:.2f}s")
        return 0

    # 建表 / 清空
    ensure_schema(reset=args.reset)
    if args.reset:
        print("已清空 product / category 表")
    print(f"分类表就绪（新增 {sync_categories()} 条）")

    existing_titles = load_existing_titles() if not args.reset else set()
    if existing_titles:
        print(f"检测到已有商品 {len(existing_titles)} 条，将跳过重复标题")

    with SessionLocal() as db:
        current_total = int(db.scalar(select(func.count()).select_from(Product)) or 0)
    if current_total >= target_total and not args.reset:
        print(f"当前商品数 {current_total} 已达到目标 {target_total}，无需新增（如需重建请加 --reset）")
        print_stats()
        if not args.no_verify:
            verify_guide_scenarios()
        return 0

    print("开始生成数据 ...")
    rows = generate_products(per_category, rng, existing_titles)
    print(f"生成完成：{len(rows)} 条")

    inserted = insert_products(rows, args.batch_size)
    print(f"本次插入：{inserted} 条")
    print_stats()
    if not args.no_verify:
        verify_guide_scenarios()
    print(f"耗时 {time.time() - started:.2f}s")
    print("=" * 78)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
