# vCellTCM Push Prompt

## Skill Prompt

```text
Use $vcelltcm-push to commit and push the current vCellTCM workspace to https://github.com/arsenal6688/vCellTCM.git. Work in C:\Syncthing\Cloud\Desktop\Codex\vCell\vCellTCM, use Lantern's local proxy if GitHub access is blocked, prefer HTTPS plus a GitHub PAT instead of password login, and tell me the final commit hash after the push.
```

## Plain Prompt

```text
把当前 vCellTCM 工作区提交并推送到 https://github.com/arsenal6688/vCellTCM.git。项目路径是 C:\Syncthing\Cloud\Desktop\Codex\vCell\vCellTCM；如果 git 不可用，就用 bundled Python 加 dulwich；如果 GitHub 连通受限，就走 Lantern 本地 HTTP 代理 http://127.0.0.1:51853；优先用 HTTPS + GitHub PAT，不要用 GitHub 密码；完成后告诉我最终 commit hash。
```

## Token Reminder

```text
如果需要认证，我会提供 GitHub PAT。请只用于当前 push，不要写入仓库文件或 Git config；任务完成后提醒我撤销或轮换 token。
```
