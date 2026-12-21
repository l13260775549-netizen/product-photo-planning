# 商业摄影空间与机位规划

`product-photo-planning` 是一个给 Codex 用的中文 Skill。做电商场景图时，它先检查商品怎么摆、相机从哪里拍，以及哪些细节可能被挡住。也可以只用它评审已有图片。

比如，同款餐盒排了三排，后排却显得又小又矮。把相机抬高能减少遮挡，但也会让盒身看起来更薄。这个 Skill 会结合盒子的实际尺寸，比较换机位、拉开排距和错开摆放的效果。

## 安装

下载仓库 ZIP 并解压，把 [skills/product-photo-planning](skills/product-photo-planning) 这个文件夹完整复制到 `~/.agents/skills/`。安装后应能找到 `~/.agents/skills/product-photo-planning/SKILL.md`。在 Codex 中新开一个对话，输入 `$product-photo-planning` 调用。

## 试一试

附上商品图，说明实物尺寸和希望保留的细节。下面这个例子只做规划。

```text
用 $product-photo-planning 帮我安排五只同款餐盒的机位。
每只长 20 cm、宽 15 cm、高 6 cm，台面可用范围是 78 × 80 cm。
从近到远摆成 2、2、1 三排。要能数清五只，还要看清后排盒身。
请给出摆法和机位，解释取舍，先不出图。
```

查看[餐盒实例](skills/product-photo-planning/references/meal-prep.md)，可以对比三种机位下的遮挡和取景范围。

## 可选的取景计算

如果商品同高、横向摆放在平整台面上，可以在仓库根目录运行下面的命令。只需 Python 3 标准库，无需联网。

```sh
python3 skills/product-photo-planning/scripts/framing.py --item 20 15 6 --rows 2 2 1 --offsets 0 0 11.5 --gaps 3 14 --camera 109 200 28 --vfov 17.5 --surface 78 80
```

这组参数下，五只盒子共占 **43 × 73 cm**。在默认的 950 × 1188 px 画幅中，前排盒身正面约高 101 px，最后两排之间约有 13 px 的纵向空隙。

计算采用直壁长方体近似。斜放、堆叠、手持或异形商品需要结合实物图判断。脚本只估算取景，实际出图需要可用的图像生成工具。详见[参数与计算依据](skills/product-photo-planning/references/framing.md)。

## 调整默认设置

[技能说明](skills/product-photo-planning/SKILL.md) 保留了原项目的竖版画幅、场景和人物风格偏好。用于其他项目时，可以在对话中指定自己的画幅与风格。
