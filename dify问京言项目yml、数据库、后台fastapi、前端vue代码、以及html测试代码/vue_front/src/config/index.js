/**
 * 全局默认配置与静态数据。
 * 所有「可配置项」都允许通过 .env 覆盖，也允许用户在界面「设置」里改。
 */

const env = import.meta.env

export const DEFAULT_DIFY_BASE = (env.VITE_DIFY_BASE || 'http://localhost').replace(/\/+$/, '')
export const DEFAULT_SHOP_BASE = (env.VITE_SHOP_BASE || 'http://127.0.0.1:8000').replace(/\/+$/, '')
export const DEFAULT_API_KEY = env.VITE_DIFY_API_KEY || 'app-dBB2cODpmWeFwYCD65zrNWJW'
export const DEFAULT_USER = env.VITE_DIFY_USER || 'web-' + Math.random().toString(36).slice(2, 10)

export const DEFAULT_SETTINGS = {
  difyBase: DEFAULT_DIFY_BASE,
  shopBase: DEFAULT_SHOP_BASE,
  apiKey: DEFAULT_API_KEY,
  user: DEFAULT_USER,
  responseMode: 'streaming',
  theme: 'light',
  showTrace: true,
  railOpen: false,
  /** 侧栏（历史对话）是否展开，桌面端会记住这个偏好 */
  sidebarOpen: true,
  inputs: {},
}

/** Dify 工作流节点标题 → 展示文案，用于「思考过程」进度条 */
export const NODE_LABELS = {
  用户输入: '接收问题',
  问题分类器: '意图识别',
  参数提取大模型: '需求理解',
  导购大模型: '导购策略',
  回答大模型: '知识回答',
  回答问题大模型: '知识回答',
  'HTTP 请求': '商品检索',
  模板转换: '结果组装',
  '直接回复 2': '生成回复',
  直接回复: '生成回复',
}

/** 商品属性白名单（与后端 app/services/product_service.py 保持一致） */
export const ATTR_GROUPS = [
  { label: '价格 / 品牌', keys: ['price', 'brand'] },
  {
    label: '规格参数',
    keys: ['ram', 'rom', 'size', 'weight', 'capacity', 'processor', 'graphicsCard',
      'resolution', 'refreshRate', 'batteryLife', 'wirelessCharge', 'stylusSupport'],
  },
  {
    label: '外观 / 材质',
    keys: ['color', 'material', 'style', 'type', 'width', 'height', 'depth',
      'soleMaterial', 'heelHeight'],
  },
  { label: '场景 / 人群', keys: ['season', 'occasion', 'targetGroup', 'purpose'] },
  { label: '其他', keys: ['os', 'energyEfficiency', 'origin', 'specialFeatures', 'isNew'] },
]

/** 属性 key 的中文名，仅用于展示友好度 */
export const ATTR_LABELS = {
  price: '价格', brand: '品牌', size: '尺寸', ram: '内存', rom: '存储', os: '系统',
  wirelessCharge: '无线充电', capacity: '容量', energyEfficiency: '能效', type: '类型',
  width: '宽度', height: '高度', depth: '深度', color: '颜色', material: '材质',
  season: '季节', occasion: '场合', style: '款式', targetGroup: '人群', origin: '产地',
  specialFeatures: '特殊功能', isNew: '新旧', soleMaterial: '鞋底材质', heelHeight: '鞋跟',
  processor: '处理器', batteryLife: '续航', graphicsCard: '显卡', weight: '重量',
  resolution: '分辨率', refreshRate: '刷新率', stylusSupport: '触控笔', purpose: '用途',
}

export const attrLabel = (key) => ATTR_LABELS[key] || key

/**
 * 首页推荐问题：按「导购追问链路」组织，点击即发起一轮真实对话。
 * 与 Dify 工作流里导购大模型的示例链路一致。
 */
export const SUGGESTION_GROUPS = [
  {
    title: '手机',
    desc: '品牌 → 屏幕尺寸 → 预算',
    icon: 'phone',
    items: [
      '我想买一部手机',
      '5000 到 8000 元的苹果手机',
      '6 到 7 英寸的手机推荐',
      '8GB 内存的安卓手机',
    ],
  },
  {
    title: '电脑',
    desc: '款式 → 品牌 → 尺寸 → 预算',
    icon: 'laptop',
    items: [
      '我想买一台笔记本电脑',
      '5000 元以内的联想笔记本',
      '14 英寸轻薄本推荐',
      '想组装一台台式电脑',
    ],
  },
  {
    title: '服饰',
    desc: '性别 → 款式 → 预算',
    icon: 'shirt',
    items: [
      '给爸爸挑一件男士大衣',
      '女士羽绒服 1000 元以内',
      '黑色的 L 码 T 恤',
      '42 码的跑步鞋',
    ],
  },
]

/** 「直达检索」快捷预设：绕过 Dify，直接打商品服务，用于核对数据 */
export const SEARCH_PRESETS = [
  { label: '手机', productName: '手机', attrs: {} },
  { label: '苹果手机 5-6英寸', productName: '手机', attrs: { brand: '苹果', size: '5英寸-6英寸' } },
  { label: '笔记本 联想 14英寸', productName: '笔记本电脑', attrs: { brand: '联想', size: '14英寸' } },
  { label: '男士大衣 100-500', productName: '衣服', attrs: { targetGroup: '男士', type: '大衣', price: '100-500' } },
  { label: '黑色T恤 L', productName: 'T恤', attrs: { color: '黑色', size: 'L' } },
  { label: '热销 Top20', productName: '', attrs: {} },
]

/** 商品卡片上优先展示的属性顺序 */
export const CARD_ATTR_ORDER = [
  'brand', 'ram', 'rom', 'size', 'color', 'type', 'style', 'capacity',
  'targetGroup', 'processor', 'resolution', 'material', 'occassion',
]

export const STORAGE_KEYS = {
  settings: 'jdwjy.settings.v1',
  conversations: 'jdwjy.conversations.v1',
  activeId: 'jdwjy.activeConversation.v1',
}
