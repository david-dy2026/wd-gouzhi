# 可选脚本用法

脚本帮助减少重复运算；不能替代图片识别、结构审查、实物试钩。AI仍需把实际图解中的公式和脚本输入逐项对照。

## 1. 针数记账

只需Python 3标准库：

```sh
python3 scripts/audit_stitches.py ledger.json --out outputs/针数校验.json
```

`ledger.json` 最小结构：

```json
{
  "rows": [
    {"id":"R1", "input":0, "steps":[{"op":"start_sc","count":6}], "expected":6},
    {"id":"R2", "from":"R1", "input":6, "steps":[{"op":"inc","count":6}], "expected":12},
    {"id":"R3", "from":"R2", "input":12,
     "steps":[{"repeat":6,"steps":[{"op":"sc"},{"op":"inc"}]}], "expected":18}
  ]
}
```

支持 `sc/hdc/dc/tr`（1进1出），`inc`（1进2出），`dec`（2进1出），`skip`（1进0出），`chain/start_sc`（0进1出），不计数的 `turn_chain/join_slip`，计数的 `slip_stitch`。`count`默认1。起立链是否计针必须按稿件确定：算作本圈一针时不能使用零输出的`turn_chain`糊过去，须把首针占位与计数建模说明清楚。

- `from`可选；填写时必须指向此前输出针数相同的那一行。新部件可从独立行开始。
- `repeat`可以嵌套，不能同时写`op`。
- 未识别的针法、非整数、输入/输出不等、旧编号导致错误固定点都会报错，不自动改答案。
- 有些特殊落针会重复使用同一旧针空间，不满足逐针消耗模型；这种情况不要伪造输入，另做人工/专项校验。

可选对称固定区检查：

```json
{"anchors":[{"row":"某78针圈","first":[19,22],"second":[58,61],"offset":39,"opposite":true}]}
```

这只检查编号范围与距离；是否确在耳孔下方仍需旧→新针位映射与位置图核对。

可选共边记账（仅限明确两侧共有边都从外圈排除的结构）：

```json
{"joins":[{"topology":"shared-edges-removed","base":36,"parts":[{"stitches":15,"shared":3,"count":4}],"expected":72}]}
```

只是36＋4×15−2×4×3＝72的算术检查，不能证明接腿顺序或空间拓扑正确。

## 2. 已检查区段图合成长页PDF

需要Python环境中的Pillow、reportlab、pypdf。没有时可在独立虚拟环境安装 `requirements.txt`，不要改用户全局环境。

区段图由AI先用可用的排版/浏览器工具生成、逐段检查；按顺序写清单，路径相对于清单文件：

```json
{
  "title":"作品名·完整版长图",
  "min_dpi":140,
  "sections":[
    {"id":"01","file":"sections/01.png"},
    {"id":"02","file":"sections/02.png"}
  ]
}
```

```sh
python3 scripts/long_pdf.py manifest.json outputs/作品名_完整版长图.pdf
```

默认物理页宽500pt、两侧各20pt边距。用高分辨率源图保证放大清晰；脚本拒绝明显不足的dpi、重复ID、未声明重复图片以及超长页面。只有图确需重复且已检查，才给该区段设置`allow_duplicate: true`。

输出PDF与 `.check.json`。**报告会写明仍需要实际渲染视觉检查**；输出文件成功不等于交付成功。使用当前环境可用的PDF渲染器查看实际文件，确认每个图表和末段完整，再复制到指定位置。不同渲染器若显示异常，按排版参考排查，不直接归咎于用户电脑。

## 3. 回归测试

安装上述可选依赖后：

```sh
python3 scripts/test_helpers.py
```

测试覆盖锁针与跳针、新旧圈不匹配、固定点偏移、模糊针法拒绝、减针重复、共有边、单页PDF顺序与高度、重复图片和超长页拒绝。测试用合成数据，不代表任何一件实物已经试钩。
