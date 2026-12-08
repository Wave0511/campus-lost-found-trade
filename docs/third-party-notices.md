# 复用来源

主工程基于 https://github.com/chtgogogo/campus-lost-found-system ，调研版本 `7a59cb18c22f1027c47c81ed48469540730d6432`。保留根目录原 LICENSE 及原源码中的声明。账号、JWT、发布、匹配、交接、站内信、识别、审计等均来自该主工程并作必要联动。

交易功能参考并适配 https://github.com/Ringo538/campus-secondhand-platform ，调研版本 `361db1c1260d8eea385ee653cbafaeb69af447fd`，主要对应 `app/models/product.py`、`app/models/order.py`、`app/api/products.py`、`app/api/orders.py` 的商品订单字段、查询及参与者权限逻辑。本项目统一用户外键、响应协议，新增来源草稿、审核、事务控制及异议。没有整体搬入第二套用户系统。

以下保留二手平台的 MIT 许可。项目报告应如实区分开源复用与新增业务实现。

```text
MIT License

Copyright (c) 2026 Ringo538

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
