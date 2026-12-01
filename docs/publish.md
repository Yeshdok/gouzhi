# 把狗指上传到自己的 GitHub

## 第一次上传

仓库名称建议使用 `gouzhi`，简介可直接填写「A 股竞价与盘中研究 Agent Skill，支持主板、创业板分时筛选、历史回放和网页工作台」。源码包解压后，在包含 `README.md` 的目录打开终端。提交整个目录可一起带上隐藏的 `.github/`、`.devcontainer/` 和 Git 配置文件。

1. 在 GitHub 点击 **New repository**。选择仓库名称和可见性，保持初始化选项为空，创建后复制仓库 HTTPS 地址。
2. 在源码目录执行下面的命令，将示例中的远程地址换成刚复制的地址。首次提交若提示缺少作者信息，请使用自己的 Git 提交姓名和邮箱。推送时使用自己的 GitHub 登录方式。

```sh
git init -b main
git add -A
git status --short
git commit -m "发布狗指 A 股研究工作台和 Agent Skill"
git remote add origin https://github.com/OWNER/REPO.git
git push -u origin main
```

3. 回到 GitHub 仓库首页，应能看到 README、`.github/workflows/gouzhi.yml`、`.github/skills/gouzhi/SKILL.md` 和 `.devcontainer/devcontainer.json`。工作流在仓库根目录的 `.github/workflows/` 生效。若仓库首页只有 ZIP 或只有一层 `gouzhi-github/`，请将解压后的内容提交到仓库根目录。
4. 打开 **Actions → 狗指回放与构建**。首次推送会触发验收。通过后在运行页查看回放摘要和两个下载项。若没有 **Run workflow** 按钮，检查工作流已进入默认分支、仓库允许 GitHub Actions，并以有写权限的账号打开。[手动运行工作流](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)

习惯使用 GitHub Desktop 时，也可只在本地执行 `git init -b main`，随后在 Desktop 选择 **File → Add Local Repository**、选择本目录、提交所有文件，再点击 **Publish repository** 新建远程仓库。此方式由 Desktop 建立远程仓库，可直接从空的本地 Git 仓库开始。

## 给别人一个可下载的 Skill

从通过验收的运行中下载 `gouzhi-skill` 并解压，得到 `gouzhi.zip` 和 `SHA256SUMS`。在仓库 **Releases → Draft a new release** 中选择对应的提交和版本标签，将这两个文件作为附件上传。说明可填写「下载 gouzhi.zip，解压后按 references/install.md 安装。随包日期为 2026-12-01，首次使用可离线回放」。确认版本和附件后发布。[GitHub Release 说明](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)

在附件所在目录，macOS 使用 `shasum -a 256 -c SHA256SUMS`，Linux 使用 `sha256sum -c SHA256SUMS`。使用者可以下载某一版本的 Skill，仓库维护者则可从对应提交重新构建。

## 可见性与随包内容

发布资料包含应用源代码、固定日期的行情归档、回归测试基准和一个上海时区文件。代码许可证以及样例行情的公开再分发范围由仓库所有者确认。需要先供自己或团队使用时，可选择私有仓库。行情更新使用匿名接口，GitHub 工作流仅需读取仓库内容。
