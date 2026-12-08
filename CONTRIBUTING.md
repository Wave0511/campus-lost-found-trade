# 团队协作说明

## 权限与克隆

仓库所有者在 GitHub `Settings → Collaborators` 邀请组员，组员接受邀请后才能访问私有仓库或直接推送。公开仓库也不代表所有人都有写权限。

```powershell
git clone https://github.com/Wave0511/campus-lost-found-trade.git
Set-Location campus-lost-found-trade
```

依赖、数据库、模型和演示账号按 README 在自己电脑上准备，Git 不同步其他人的本机环境。

## 开发与上传

先确保工作区没有未处理修改，再同步并创建功能分支：

```powershell
git switch main
git pull --ff-only origin main
git switch -c feature/product-image-upload
```

前端修改在 `web` 下执行类型检查、测试和构建；后端修改运行相关 pytest。数据库结构变化增加迁移，接口变化同步文档。

```powershell
git status
git diff
git add web/src/views/TradeAdminView.vue
git commit -m "feat: add draft image upload"
git push -u origin feature/product-image-upload
```

分支名和 `git add` 的文件路径按实际修改替换。**commit 仅保存在本机，push 才上传 GitHub。** 上传后在 GitHub 创建 Pull Request，目标为 `main`，写明改动和验证结果，由组员查看后合并。

合并后其他成员要 `git pull` 才会取得更新。有写权限的成员可直接推送主分支，但推荐功能分支和 Pull Request。这是协作建议，不代表已经配置强制分支保护。不要强制推送共享主分支；遇到冲突应获取远端更新并处理冲突，不能覆盖队友代码。

## 不提交的文件

- `.env`、访问令牌、真实密码和 `.local` 演示账号文件。
- 数据库及导出、用户上传图片、个人资料。
- `.venv`、`node_modules`、`dist`、日志和缓存。
- 模型权重、训练数据；提交加载代码、依赖与获取说明即可。

配置模板可以提交，真实配置各自在本机生成。提交前检查 `git diff --cached`；`.gitignore` 不会移除已被 Git 跟踪的敏感文件。

## 当前可接手内容

- 前端：草稿图片替换、公示期限调整入口、实际浏览器验收。
- 模型：部署权重、核对分类映射与 YOLO-World 提示词、验证识别和 CLIP 精排效果。
- 后端：按团队确定的范围扩展，维护认领和交易一致性。交易专属聊天需单独实现，真实支付暂不在首版范围。

保留原开源版权与许可，README 和报告如实注明复用来源。
