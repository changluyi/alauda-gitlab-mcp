# Alauda GitLab MCP Server

一个用于 GitLab 集成的 Model Context Protocol (MCP) 服务器。

## 功能

### 项目管理
- 列出和搜索项目
- 获取项目详情

### Merge Request
- 列出 MR
- 获取 MR 详情
- 创建 MR
- 合并 MR

### Issue 管理
- 列出 Issues
- 获取 Issue 详情
- 创建 Issue

### 代码操作
- 搜索代码
- 获取文件内容

### Pipeline
- 列出 Pipelines
- 获取 Pipeline 详情
- 触发 Pipeline

### 分支管理
- 列出分支
- 获取分支详情

### Commit
- 列出 Commits
- 获取 Commit 详情

## 安装

### 方式一：使用 uvx (推荐)

```bash
# 添加到 Claude Code 配置
claude mcp add gitlab -s user \
  -e GITLAB_URL="https://gitlab-ce.alauda.cn" \
  -e GITLAB_TOKEN="your-access-token" \
  -- uvx --from git+https://github.com/changluyi/alauda-gitlab-mcp.git alauda-gitlab-mcp
```

### 方式二：使用本地安装

```bash
# 克隆仓库
git clone https://github.com/changluyi/alauda-gitlab-mcp.git
cd alauda-gitlab-mcp

# 创建虚拟环境并安装依赖
python -m venv venv
source venv/bin/activate
pip install -e .

# 添加到 Claude Code 配置
claude mcp add gitlab -s user \
  -e GITLAB_URL="https://gitlab-ce.alauda.cn" \
  -e GITLAB_TOKEN="your-access-token" \
  -- ./venv/bin/python ./src/alauda_gitlab_mcp/server.py
```

## 配置

设置以下环境变量：

| 变量 | 描述 | 必需 |
|------|------|------|
| `GITLAB_URL` | GitLab 服务器地址 | 是 |
| `GITLAB_TOKEN` | GitLab Access Token | 是 |

### 获取 Access Token

1. 登录 GitLab
2. 进入 Settings > Access Tokens
3. 创建一个新的 Personal Access Token
4. 选择需要的权限范围（推荐：api, read_api）

## 工具列表

### 项目
| 工具名称 | 描述 |
|---------|------|
| `list_projects` | 列出 GitLab 项目 |
| `get_project` | 获取项目详情 |

### Merge Request
| 工具名称 | 描述 |
|---------|------|
| `list_mrs` | 列出项目的 Merge Requests |
| `get_mr` | 获取 MR 详情 |
| `create_mr` | 创建新的 MR |
| `merge_mr` | 合并 MR |

### Issue
| 工具名称 | 描述 |
|---------|------|
| `list_issues` | 列出 Issues |
| `get_issue` | 获取 Issue 详情 |
| `create_issue` | 创建新的 Issue |

### 代码
| 工具名称 | 描述 |
|---------|------|
| `search_code` | 在项目中搜索代码 |
| `get_file` | 获取文件内容 |

### Pipeline
| 工具名称 | 描述 |
|---------|------|
| `list_pipelines` | 列出 Pipelines |
| `get_pipeline` | 获取 Pipeline 详情 |
| `trigger_pipeline` | 触发新的 Pipeline |

### 分支
| 工具名称 | 描述 |
|---------|------|
| `list_branches` | 列出分支 |
| `get_branch` | 获取分支详情 |

### Commit
| 工具名称 | 描述 |
|---------|------|
| `list_commits` | 列出 Commits |
| `get_commit` | 获取 Commit 详情 |

## 特性

- **自动禁用代理**: 解决企业环境中常见的代理连接问题
- **重试机制**: 自动重试失败的请求
- **简洁输出**: 格式化的 JSON 输出，便于阅读
- **完整功能**: 支持项目管理、MR、Issue、Pipeline 等完整操作

## 许可证

MIT

## 作者

Changlu Yi (clyi)
