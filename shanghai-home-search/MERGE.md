# 如何把本目录并入 JChord85/Housing

本目录是一个完整的子项目，放进 Housing 仓库时保持文件夹名为 `shanghai-home-search/`，这样内部的相对路径（`data/`、`notes/`、`map/`、`score.py`）不用改。

源仓库（目前公开）：https://github.com/HJN-Bot/shanghai-home-search  
源分支：`jimmy/housing-subproject`  
要拷贝的路径：仓库里的 `shanghai-home-search/` 这一层，不是仓库根目录（根目录还保留着旧的一份同样文件，避免把整个仓库结构带进去）。

下面在已经克隆好的 Housing 仓库根目录里执行。把 `/path/to/Housing` 换成实际路径。

---

## 方法一：复制目录（推荐）

一次拷贝，结构最干净，也不要求 Housing 必须能访问 GitHub 的 subtree 工作流。

```bash
git clone --branch jimmy/housing-subproject --single-branch --depth 1 \
  https://github.com/HJN-Bot/shanghai-home-search.git /tmp/shanghai-home-search-src

cd /path/to/Housing
cp -R /tmp/shanghai-home-search-src/shanghai-home-search ./shanghai-home-search

git add shanghai-home-search
git status
git commit -m "Add shanghai-home-search as a subproject"
```

以后若源分支有更新，再拉一次并同步该文件夹即可，例如：

```bash
git -C /tmp/shanghai-home-search-src fetch origin jimmy/housing-subproject
git -C /tmp/shanghai-home-search-src checkout jimmy/housing-subproject
git -C /tmp/shanghai-home-search-src pull --ff-only origin jimmy/housing-subproject

cd /path/to/Housing
# 先看差异再覆盖，避免冲掉你们在 Housing 里改过的权重或打分
diff -ru shanghai-home-search /tmp/shanghai-home-search-src/shanghai-home-search | less
rsync -a --delete /tmp/shanghai-home-search-src/shanghai-home-search/ ./shanghai-home-search/
git add shanghai-home-search
git commit -m "Update shanghai-home-search subproject"
```

如果 Housing 里已经改过 `weights.yaml` 或 `data/community_scores.csv`，不要直接 `--delete` 覆盖这两份文件，改为只同步笔记和数据，或先把你们的改动复制出来再合并。

---

## 方法二：git subtree

适合希望保留「从哪个提交引进来」的记录。注意：源分支的仓库根不等于本子项目，要先接到临时目录，再只留下 `shanghai-home-search/`。

```bash
cd /path/to/Housing

git subtree add --prefix=_from_shs \
  https://github.com/HJN-Bot/shanghai-home-search.git jimmy/housing-subproject --squash

git mv _from_shs/shanghai-home-search shanghai-home-search
git rm -r _from_shs
git commit -m "Keep only the shanghai-home-search subproject folder"
```

以后更新（同样要处理多余的仓库根文件）：

```bash
cd /path/to/Housing
git subtree pull --prefix=_from_shs \
  https://github.com/HJN-Bot/shanghai-home-search.git jimmy/housing-subproject --squash
# 若 shanghai-home-search/ 已存在，改为把 _from_shs/shanghai-home-search 里的更新合并进去
# 再删除 _from_shs，不要把源仓库根目录的 README、data 留在 Housing 根上
```

若觉得 subtree 更新步骤烦琐，用方法一即可。

---

## 并入之后本地检查

```bash
cd /path/to/Housing/shanghai-home-search
python3 score.py
# 用浏览器打开 map/index.html
```

不需要 Docker，也不需要安装 Python 包。

---

## 请不要做的事

- 不要把源仓库根目录整仓并进 Housing（会多出一份重复的 `data/`、`notes/`，路径也容易乱）。
- 不要 force push。
- 不要提交抓取脚本或网页缓存（本子项目里本来就没有）。
- 源仓库若仍是公开的，并入私有 Housing 之后，公开仓库里的预算和房源清单依然可见；若要停止公开，需要另改源仓库可见性。
