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
