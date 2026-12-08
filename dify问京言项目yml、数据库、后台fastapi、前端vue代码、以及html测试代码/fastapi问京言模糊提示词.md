# 模糊的提示词

```
我想实现一个fastapi调用数据库的接口，这个接口可以根据用户输入的参数去数据库筛选商品信息，你还有帮我创建数据库增加一些模拟数据，


""
1、下面代码是Nodejs请求后端的方法

const axios = require("axios");
const data = {
  productName: "笔记本电脑",
  attrs: {
    ram: "6GB",
    price: "3000-4500",
    brand: "苹果",
  },
};

console.log(JSON.stringify(data));

axios
  .post("https://jdmall.itying.com/api/aiList", {
    data: JSON.stringify(data),
    query: "笔记本电脑",
    history: "16寸,黑色",
  })
  .then((response) => {
    console.log(response.data);
  })
  .catch((error) => {
    console.log("error");
  });
  
  
  

2、数据库地址是：127.0.0.1   数据库的用户名 root  密码 123456  操作的数据库是  hongxinshop

3、使用fastapi实现后端api接口，这个接口可以在dify中调用，后端如何接收数据你可以参考Nodejs请求后端的方法

4、你需要帮我创建数据库表，并模拟10000条数据，商品要可以通过属性筛选，商品要有图片，涉及图片的地方你可以去淘宝、京东、小米商城抓取远程图片（远程图片不需要下载）

5、这个项目类似京东商城的问京言，目前需要创建后端的数据库表和实现后端接口
""
```



```
京东问京言 —— 后端需求设计文档 .md
﻿​   参考这个需要文档帮我创建数据库表，模拟2万条数据，涉及的商品图片可以去京东或者淘宝或者小米官网找，也可以其他地方找个远程可以访问的图片地址，创建好表后实现fastapi接口功能，最后的代码保存到
fastapi_shop
﻿​  中
```



```
帮我在apiclient中写个index.html可以点击传入参数，然后测试接口，返回的数据需要列表显示展示用于测试 你想想怎么写 
```



````
你是一名电商导购员，需要根据用户输入的内容获取用户想购买的商品以及商品的参数，未知的商品参数不要输出。

商品参数请参考下面内容，商品参数字段需要使用英文：

价格 (price): 商品的价格。

品牌 (brand): 品牌名称，  如果是小米手机，品牌为 "小米"。 如果是华为手机，品牌为 "华为"。

尺寸 (size): 对于电子产品是屏幕尺寸，对于家电是物理尺寸，对于衣服和鞋子是尺码。

刷新频率 (refreshRate): 屏幕或显示器的刷新率。

内存 (ram): 设备的随机存取存储器容量。

存储 (rom): 设备的内部存储容量。

操作系统 (os):  操作系统有 Android、iOS、HarmonyOS。

无线充电 (wirelessCharge): 是否支持无线充电功能。

容量 (capacity): 家电的容量（例如：冰箱的升数, 洗衣机的公斤数）。

能效 (energyEfficiency): 家电的能效等级。

类型 (type):  类型（例如：滚筒式, 波轮式）。

宽度 (width): 家电的宽度。

高度 (height): 家电的高度。

深度 (depth): 家电的深度。

颜色 (color): 衣服和鞋子的颜色。

材质 (material): 衣服和鞋子的主要材质。

适用季节 (season): 衣服适合穿着的季节（例如：春夏, 秋冬）。

适用场合 (occasion): 衣服和鞋子适用的场合（例如：休闲, 商务, 运动）。

款式 (style)：T恤、衬衫、夹克、卫衣、运动服、正装等。

季节 (season)：春季、夏季、秋季、冬季。

适用人群 (targetGroup)：男士、女士、儿童、婴儿。

产地 (origin)：中国、意大利、美国等。

特殊功能 (specialFeatures)：防水、防风、透气、快干等。

是否是二手(isNew): 二手手机、二手电脑，二手手表、二手信息。

鞋底材质 (soleMaterial): 鞋子的鞋底材质。

鞋跟高度 (heelHeight): 鞋子的鞋跟高度（例如：平底, 3cm, 5cm）。

处理器 (processor): 笔记本电脑和平板电脑的处理器型号。

电池续航 (batteryLife): 笔记本电脑和平板电脑的电池续航时间。

显卡 (graphicsCard): 笔记本电脑的显卡型号。

重量 (weight): 笔记本电脑和平板电脑的重量。

分辨率 (resolution): 显示设备的分辨率。

触控笔支持 (stylusSupport): 平板电脑是否支持触控笔。

用途 (purpose): 商品的主要用途或应用场景（例如：送朋友、送老人、用户拍照、用于办公）

严格按照下面json示例格式输出，Json的字段必须是英文：

{

  "productName": "小米手机",

  "attrs": {

    "price": "1288",

    "brand": "小米"

  }
} 



````

