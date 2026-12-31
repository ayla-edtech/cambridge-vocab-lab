# Cambridge Vocabulary Lab

A small, dependency-free prototype for teachers who want to count and compare English vocabulary across teaching materials, including practice for A2 Key and B1 Preliminary.

**想了解词族与英语学习的关系？** 请阅读[英语语言知识指南](LANGUAGE_GUIDE.md)，了解相关语言知识和教学建议。

## Start

Python 3.10 or later. No packages or account required.

```sh
python vocab_lab.py --reading examples/reading.txt --listening examples/listening.txt -o frequency.csv
python -m unittest -v
```

The CSV contains:

- `word`: normalized word form or known base form in grouping mode
- `frequency`: total occurrences in selected files
- `reading_frequency`: occurrences in material passed to `--reading`
- `listening_frequency`: occurrences in material passed to `--listening`
- `source_count`: number of files containing the form
- `sources`: filenames containing the form
- `word_forms`: each original spelling and its count (e.g. `walk:1;walked:2`)

Example output (selected columns):

| word | frequency | reading_frequency | listening_frequency |
| --- | ---: | ---: | ---: |
| museum | 2 | 2 | 0 |
| school | 2 | 0 | 2 |
| saturday | 2 | 1 | 1 |

Each option accepts one or more files, e.g. `--reading file1.txt file2.txt --listening transcript.txt`. The same file is counted once per group; assigning it to both groups is an error. Provide either reading, listening, or both.

The original unclassified mode remains available: `python vocab_lab.py examples/reading.txt examples/listening.txt -o frequency.csv`. In this mode, `frequency` counts all files but both skill columns are zero because their types were not specified. Do not mix the unclassified and classified modes.

Open it in Excel or another spreadsheet editor and sort/filter as needed.

## Optional word-form grouping

By default the analyzer counts surface forms separately. Add `--lemmatize` to group common known inflections:

```sh
python vocab_lab.py --reading examples/reading.txt --listening examples/listening.txt --lemmatize -o frequency.csv
```

For illustration, input `walk walks walked walking went gone` produces two grouped rows:

| word | frequency | word_forms |
| --- | ---: | --- |
| walk | 4 | walk:1;walked:1;walking:1;walks:1 |
| go | 2 | gone:1;went:1 |

Reading/listening counts are retained after grouping, and `word_forms` makes every merge auditable. The bundled lexicon in `lemma.py` covers common regular/irregular verbs and plural nouns, including spelling changes. Extend its families to support additional classroom vocabulary. Unknown words and a list of ambiguous forms (e.g. *saw*, *left*, *news*) are left unchanged. This deliberately conservative, dependency-free mode is not full contextual lemmatization; it has limited coverage and may still group different parts of speech. Review results where the distinction matters.

## Search an original word

Use `--search WORD` to see only a word family's spellings that actually occur in the selected text files, with a separate frequency for each spelling.

```sh
python vocab_lab.py --reading reading.txt --listening transcript.txt --search walk -o walk.csv
```

For example, if the reading text contains `walk walked walked` and the listening transcript contains `walking walked`, the query `walk` produces:

| lemma | word_form | frequency | reading_frequency | listening_frequency |
| --- | --- | ---: | ---: | ---: |
| walk | walked | 3 | 2 | 1 |
| walk | walk | 1 | 1 | 0 |
| walk | walking | 1 | 0 | 1 |

The unused form `walks` is not listed. Results also include the number and names of the files where each spelling appears. The terminal shows a summary and the CSV defaults to `word_search.csv`. Queries are case-insensitive; searching a known form such as `walked` resolves to the same base word. Search uses the conservative grouping lexicon automatically, so `--lemmatize` is not required. For each result, `match_status` is `base`, `known`, or `ambiguous`. Search includes explicitly listed ambiguous candidate forms: for example, searching `see` can display an observed `saw` as `ambiguous` without claiming it has that meaning in context. These candidates still remain separate in the full grouped frequency report. If the search query itself is ambiguous or unknown, it uses its exact spelling. A search with no matching forms produces an empty CSV with headers.

## Scope

Frequency is not an official CEFR level, exam requirement, or teaching-priority label. The examples are original teaching samples, not Cambridge exam content. Only provide text that you have permission to process; do not publish copyrighted exam material or identifiable student records.

## 词形词库更新

- 已补充 KET（A2）课堂常用规则动词，覆盖第三人称单数、过去式和现在分词。
- 已补充 PET（B1）课堂常用规则动词，并收录部分常见英美拼写差异。
- 词库是教学参考，并非官方考试词表；可能有多种意义的词形仍需结合语境判断。

## 不规则动词

已补充三态常见的动词，例如 break、broke、broken，覆盖第三人称单数和现在分词。像 lay 这样可能对应多个原词的形式会保留，便于教师复核。

## 名词复数与比较等级

已补充名词复数、形容词比较级和最高级。例如 knife、knives 以及 big、bigger、biggest。多义词形仍会保留原样，避免归并错误。

## 检查词库覆盖情况

使用下方命令，将未收录词形和需要结合语境判断的词形输出到独立表格。未收录不代表拼写错误，也不代表考试超纲。

```sh
python vocab_lab.py --reading examples/reading.txt --coverage -o coverage.csv
```

## Next steps

- Expand word-form grouping and add optional stop-word filters
- Extend the reading/listening classification to speaking and writing
- User-provided CEFR and receptive/productive vocabulary annotations
- Exportable review lists and a teacher-friendly interface

## 自定义词族表

教师可以参考 [词族表模板](custom_families_example.csv) 建立自己的词库。

- 第一列填写原词，第二列填写变形，多个变形用空格分隔。
- 每行表示一个词族。只填写确认过的词形，不要靠词尾直接推断。弯撇号会统一为直撇号，便于匹配文本。

使用自定义词族时，原有内置词库仍然生效，并且不会被修改。

```sh
python vocab_lab.py --reading examples/reading.txt --lemmatize --custom-families custom_families_example.csv
```

如果自定义词形与内置词库冲突，程序会提示复核。教师确认要覆盖内置词形时，才添加 `--allow-custom-overrides`；自定义表内部的冲突必须先修改。

### 导出词族表

确认过的教师词库可以再次导出，便于分享与备份，导出的表格可直接重新导入。

```sh
python vocab_lab.py --custom-families custom_families_example.csv --export-custom-families -o my_families.csv
```

## 原文定位

原文定位以句子为单位，记录每句的顺序、所在行和字符起止位置。程序支持常见句末标点、换行以及部分常见缩写；复杂排版可能需要教师复核。

查找某个词的原文语境时，会同时找出该词已收录的变形，保留实际拼写及所在句子，不会将相似但不属于该词族的词误当作结果。

结果会用醒目的括号标出本次命中的词形，例如“我们查询 walk 时，显示 We 【walked】 home.”。原句和原始位置会同时保留。

### 筛选语境

可分别保留阅读或听力语境。歧义词形默认显示并标记；仅复习已确认词形时，可以排除歧义结果。

### 原文语境导出

下方命令会导出原词、实际词形、原句、高亮原句、文件名称、所在行和字符位置。添加 `--context-confirmed-only` 可以排除歧义词形。

```sh
python vocab_lab.py --reading examples/reading.txt --listening examples/listening.txt --context visit -o context.csv
```

## 英语缩略形式

缩略形式在听力中尤其值得关注。词库已记录常见否定形式，例如 don't、do not 以及 won't、will not，方便教师解释原文中的实际拼写。

同时收录主语和助动词组成的缩略形式，例如 we're、we are，I've、I have。原文实际拼写仍然保留，不强制替换。

像 she's 和 I'd 这样的形式有不止一种展开方式。程序会显示所有收录的语法候选，帮助学生结合上下文区分，不直接认定其中一种。

### 缩略形式的原文语境

分析时会记录原文拼写、候选展开和对应句子。例如学生可以从语境观察 I'm 与 I am 的关系，也可以看到弯引号与直引号的实际写法。

### 导出缩略复习表

两种表可分别导出实际词频和原文语境。即使缩略形式有多个展开候选，每实际出现一次也只计一次。

```sh
python vocab_lab.py --listening examples/listening.txt --contractions
python vocab_lab.py --listening examples/listening.txt --contraction-context
```

## 连字符复合词

英语复合词有时用连字符连接，如 part-time 和 well-known。程序已经能够识别这种拼写，并保留原文位置供教师复核。

同一复合词可能使用不同的连字符字形。程序将普通、标准 Unicode 和不换行连字符统一统计；原文仍保留，并且不会把长破折号误当作连字符。

含多个连字符的形式也能作为一个完整复合词识别，如 state-of-the-art 或 mother-in-law，不会只截取其中一部分。

### 选择拆分或整体统计

默认沿用拆分规则。教师想把复合词作为完整词汇复习时，可使用整体统计选项；普通统计结果将把 part-time 计为一个词。

```sh
python vocab_lab.py --reading examples/reading.txt --hyphen-mode merge
```

### 导出复合词复习表

单独导出复合词的出现频次，以及原句、组成部分和来源。无论普通词频表选择拆分还是合并，独立复合词表始终使用完整词形。

```sh
python vocab_lab.py --reading examples/reading.txt --compounds
python vocab_lab.py --reading examples/reading.txt --compound-context
```

## 考试文本清理

独占一行的题号不属于学习词汇。清理规则可以标记这类行，而不会去掉正文中的数字或移动原文位置。

可选排除独立页码、试卷题头及页脚。例如 Page 2 of 8、Reading Part 1 等。规则只匹配完整行，不会删除正文中正常出现的相似表达。

考试说明中的词汇也可能值得学生学习，因此默认保留。教师只想分析正文时，可选择排除常见的独立说明句，例如提示听力材料播放次数的句子。

### 手动排除指定行

不同资料的排版差异很大。教师还可以指定要排除的行号，例如第 2 行及第 5 至 7 行。程序会保留原文字符位置，方便之后追查。

### 清理与排除日志

清理功能可应用于普通统计和其他语境报告。日志记录文件名、行号、排除原因和实际内容，不修改输入文件。手动指定的行号会应用到所有输入文本。

```sh
python vocab_lab.py --reading examples/reading.txt --clean-exam-text --exclude-instructions --filter-audit excluded.csv
```

## 基础词筛选与重点复习

教师可以自行选择要暂时隐藏的基础词，例如 a、an、the、of。此操作仅改变普通词频表的展示，完整统计会自动另存，原始频次不会丢失。

```sh
python vocab_lab.py --reading examples/reading.txt --hide-words a,an,the,of -o frequency.csv
```

### 重点基础词保护

a、an、of 即使在普通词频表中设置隐藏，也会自动存入独立的重点基础词表。学生可以据此复习 KET 的冠词辨析，以及 PET 的介词搭配；级别是教学建议，并非官方考频认定。

### KET 冠词辨析摘录

a 和 an 的选择取决于下一个词的起始音素，而不是单纯看首字母。例如 an hour、a university。程序摘录真实语料中的冠词和下一词，并提示已知例词规律；其他词的读音仍需教师核对。

### PET 介词搭配摘录

程序重点寻找 proud of、instead of、a copy of 等常见搭配，并保留实际句子。没有命中内置搭配的 of 也会摘出前后相邻词，供教师判断是否值得复习。

### 单独导出语法复习摘录

隐藏基础词后，除了完整词频和重点词表，程序还会自动生成含 a/an 及 of 实际例句的独立复习摘录。也可以不运行普通词频统计，单独导出：

```sh
python vocab_lab.py --reading examples/reading.txt --grammar-review -o grammar_review.csv
```

## 相对词频

两份材料的总词数可能差异很大，因此不能直接比较某词的出现次数。程序先计算每份文件的总词数，作为统计分母；重复指定同一个文件不会重复计算。

每千词频次等于某词出现次数除以材料总词数，再乘以 1000。它体现该词在语料中出现的相对密度，不能单独代表考试难度或教学重要性。

阅读、听力的密度也要分别用对应材料总词数计算。例如阅读出现 2 次、听力出现 1 次，不代表阅读密度一定更高，需要结合各自的总词数判断。

### 空材料与短文本

当材料没有可统计词汇时，相对词频为空而非零；不足 100 词时会标注短文本提示。短文本中的每千词频次容易被少数出现放大，教师比较时需要留意。

### 导出语料对比

相对词频表同时保留实际次数、总词数、阅读及听力的每千词频次与差值。可单独导出各文件的总词数，以核对比较的分母。

```sh
python vocab_lab.py --reading examples/reading.txt --listening examples/listening.txt --relative-frequency
python vocab_lab.py --reading examples/reading.txt --listening examples/listening.txt --document-totals
```

## 试卷来源定位

教师可以用[来源表模板](source_metadata_example.csv)填写每份材料的考试级别、试卷名称、测试编号、题型部分及技能。模板使用原创课堂示例，并不代表官方真题。

来源表支持 UTF-8 编码。文件位置可以填写相对于来源表所在文件夹的路径。程序会检查表头、重复文件与不存在的文件，并指出需要修改的行号。

### 按试卷与题型统计

同一单词在不同试卷、测试或题型中的出现次数会分别计算。教师可以据此找到某一题型中值得复习的词，而不是只看到全部试卷的总频次。

同一个词可能跨试卷出现。来源搜索会同时保留实际变形词形、原句、考试级别及题型，并支持按指定的级别、试卷或题型查找。

### 导出试卷来源报告

来源清单、各题型词频和原词来源搜索可分别导出。实际语料由教师在来源表中指定，无需重复输入文件路径。

```sh
python vocab_lab.py --source-metadata source_metadata_example.csv --source-report
python vocab_lab.py --source-metadata source_metadata_example.csv --part-frequency --lemmatize
python vocab_lab.py --source-metadata source_metadata_example.csv --source-search visit
```

## 词汇考试级别标注

教师可使用[词汇级别模板](level_annotations_example.csv)记录单词的 A2、B1 或 B2 教学级别，并注明义项及信息来源。模板仅作原创演示，不是剑桥官方考试词表。

教师可导入自己整理、有使用权限的词表。程序核查字段、级别和来源，并拒绝完全重复的记录；不联网抓取或默认附带受保护的试题词表。

同一个词可能涉及多个词义和多个学习级别。程序保留每项标注的级别、义项和来源，而不复制词频行或增加实际出现次数。

### 级别筛选

教师可以按一个或多个级别筛选，也可查看尚未标注级别的词。这些未标注词不等于超纲词，需要教师结合实际语料进一步判断。

### 跨级别覆盖报告

报告展示各级别覆盖的词数和出现次数。一个词可以同时属于多个级别，所以覆盖率之间可能重叠，不能简单相加。报告只依据教师上传的标注表。

```sh
python vocab_lab.py --reading examples/reading.txt --level-list level_annotations_example.csv --level-report
python vocab_lab.py --reading examples/reading.txt --level-list level_annotations_example.csv --level-coverage
```

## 词性标注

同一个词可能有多个词性，如 book 可以是名词，也可以是动词。教师可以通过[词性模板](pos_annotations_example.csv)登记词性、义项与标注来源。

教师可用自己的词性标注表补充课程需要的词汇。导入时会检查词性名称、来源和重复记录，并提示错误行。

当某词存在多个候选词性时，词频表保留完整候选和义项。即使一个词对应名词和动词，实际词频也只计一次。

### 结合原句确认词性

词性复习表会列出实际句子、候选词性及教师确认栏。同一个 book 在不同原句中的词性可以分别确认，不会因一次标注而改变其他语境。

### 导出词性复习与分类

词性报告区分单一候选、多候选和未标注。分类频次不重复累计，教师可为原文语境填写确认栏，再导入确认结果。

```sh
python vocab_lab.py --reading examples/reading.txt --pos-list pos_annotations_example.csv --pos-report
python vocab_lab.py --reading examples/reading.txt --pos-list pos_annotations_example.csv --pos-context book
python vocab_lab.py --reading examples/reading.txt --pos-list pos_annotations_example.csv --pos-summary
```

## 词汇掌握要求

一个词在考试材料中出现，不一定要求学生能熟练写出。教师可以分别标记认读、听辨、拼写和主动表达的学习目标。这四种能力不自动互相替代。

教师可以用[掌握要求模板](learning_targets_example.csv)为原词设置学习目标，并记录目标来源。未标注的词保持空白，不会根据出现次数推断学生必须掌握何种能力。

### 细分到词形、词性与义项

例如 book 作为动词表示“预订”时，可以单独设定主动表达目标；books 这一复数形式则可以设定拼写目标。教师可使用[详细掌握要求模板](learning_targets_detailed_example.csv)分别登记。

### 按学习阶段设置要求

基础、强化、考前复习可以使用不同目标。例如基础阶段先练认读和听辨，考前再补拼写和主动表达。教师可使用[分阶段模板](learning_targets_stage_example.csv)调整，不需要修改原始词频。

### 导出分目标练习

根据实际材料与教师标注，可分别生成认读、听辨、拼写和主动表达的复习提示。此处的词义及词性是教师设定的练习目标，不是程序自动理解原句的结果。

```sh
python vocab_lab.py --reading examples/reading.txt --target-list learning_targets_stage_example.csv --target-practice --learning-stage exam_prep
```

## 词频筛选阈值

教师可以设置最低出现次数。达到阈值的词会保留在展示结果中，但原始词频不会丢失，方便之后根据教学需要调整。

阅读和听力可以设置不同的最低频次。教师若只想补足听力常见词，可以专门提高听力阈值，而不改变阅读统计。

### 按来源文件数筛选

某词出现多次，可能只是由于它在一篇文章中反复出现。教师可设置最低来源文件数，筛选在多份材料中反复出现的词。

如果复习时间有限，可以在频次和来源条件满足后仅保留前若干个词。相同频次按词形排序，结果可以重复获得。

### 保存和重复使用筛选方案

可保存总词频、技能词频、来源数、前 N 项以及隐藏词的组合。使用相同方案时，原始完整词频仍会另存。

```sh
python vocab_lab.py --reading examples/reading.txt --min-frequency 2 --top 20 --save-filter review.json
python vocab_lab.py --reading examples/reading.txt --filter-config review.json
```

## 本地匿名学情记录

教师可以用 S-001 这类匿名编号维护学情，避免记录真实姓名和联系方式。默认学情文件位于本地的 local_data 文件夹，该文件夹不会被提交到公开仓库。

教师可以分别标记每个匿名学生的已掌握、未掌握和待复习词汇。未记录的词保持“未追踪”，不直接认定学生不会。

### 生成个性化复习清单

根据学生的记录，从课程词频中选择未掌握和待复习词。教师也可以将未追踪词加入清单。这些结果仅供本地课堂使用。

### 复习进度

每次确认学习状态会保留日期和历史。教师可以查看已记录词汇的掌握比例与复习次数；尚未记录的词不计入掌握比例的分母。

### 私密导出

匿名学情工具独立运行，生成的个性化 CSV 默认保存在被忽略的 local_data 文件夹。请勿将该文件夹或学生资料上传 GitHub。

```sh
python student_progress.py mark S-001 book unmastered
python student_progress.py summary S-001
python student_progress.py review S-001 frequency.csv
```

## 双语复习表

教师可使用[英中词汇模板](bilingual_review_example.csv)登记英文、中文释义、词性、义项和来源。同一个词的不同含义可以分别填写，便于学生精准复习。

教师可导入自己有使用权限的教学释义表。程序会检查必要字段与重复词条，并标出错误行，不自动抓取或发布第三方词典内容。

选择义项时，教师可以明确指定词性或义项，例如只复习 book 的动词含义。没有指定时保留所有候选，不自动把“书”或“预订”认定为唯一正确解释。

### 缺释义提示

实际语料中的词如果没有对应中文释义，复习表会保留该词并提示待补充，不自动编造译义。多义词可有多条释义，但每条引用的频次都是同一个词的原始次数，不能相加。

### 中英遮挡自测

可以只显示英文，让学生填写中文；也可以反过来练习主动提取英文。答案另存，缺释义的词暂不出题。

```sh
python vocab_lab.py --reading examples/reading.txt --bilingual-list bilingual_review_example.csv --bilingual-review
python vocab_lab.py --reading examples/reading.txt --bilingual-list bilingual_review_example.csv --bilingual-test en-zh --answer-output answers.csv
```

## 直接粘贴文本

不用提前新建文本文件。运行下方命令后，可以直接粘贴一段英文内容，完成输入后结束标准输入（Windows 通常为 Ctrl+Z 后按回车）。

```sh
python vocab_lab.py --paste -o frequency.csv
```

### 分别粘贴阅读和听力

阅读与听力可以分别粘贴，两段材料用独占一行的 ::END:: 结束。系统会分别统计对应技能，不会将两种材料混在一起。

```sh
python vocab_lab.py --paste-reading --paste-listening
```

也可以给多份粘贴材料分别命名，每段使用 ::END:: 结束。名称会成为来源记录，方便定位不同课堂练习。

```sh
python vocab_lab.py --paste-named reading:练习一 --paste-named reading:练习二
```

### 粘贴检查

如果文本没有英文内容、含异常控制字符，或与之前粘贴内容重复，程序会提醒重新检查。重复内容不会在用户不知情的情况下被当成两份语料计数。

粘贴与文件输入使用同一套清理、词频、原词搜索及语法复习方法。无论分析成功或失败，程序都会清理粘贴文本的临时副本；只有用户选择的本地报告保留。

## 离线可视化

词频柱状图可以帮助教师快速看到出现次数较多的词。图表在本地生成，不需要把考试材料上传到外部可视化服务。

阅读和听力词频可以使用并列的柱子展示，采用同一横轴比较实际出现次数。不同材料长度仍需要参照相对词频表判断。

### 词形出现分布

开启原词归并后，图表可以展示某个原词下各个真实变形的频次，例如 walk、walked、walking。分布总数必须与原词总次数一致。

级别覆盖图依据教师导入的标注表计算 A2、B1、B2 及未标注词的语料覆盖率。多级别词可能同时进入几个类别，因此不能把各柱百分比直接相加。

### 离线综合报告

生成的 HTML 文件可直接在本地浏览器打开，包含高频词、技能对比、词形分布和可选的级别覆盖。不需要安装绘图库或联网。

```sh
python vocab_lab.py --reading examples/reading.txt --listening examples/listening.txt --lemmatize --visual-report -o report.html
```

## 本地教师界面

运行以下命令，浏览器打开本机地址即可使用界面。服务只监听本机，不向互联网开放，也不需要账号。

```sh
python local_app.py
```

在界面中，可分别选择阅读、听力的本地文本文件，也可以直接粘贴到相应文本框。文件内容只在本机读取。

### 选择分析方式

界面提供原词归并、连字符整体统计和考试文本清理选项。底层使用原有分析流程，因此不需要学习命令行参数也可以操作。

界面可以填写一个英文原词，直接搜索材料中实际出现的变形和原句。需要只查看确定词形时，可以勾选排除歧义词形。

### 查看结果和导出

分析结果会以表格显示，前 500 行便于快速检查；点击导出可下载完整 CSV。错误提示会说明需要修改的内容，分析完成后仍保留界面上的输入供本地复核。

## 自动测试

跨功能测试使用原创小语料，将普通词频、原词搜索、语境、语法摘录及相对词频结果交叉核对，同时检查输出不会覆盖原始输入。运行 `python -m unittest discover -v` 即可检查完整测试集合。

词库质量检查会识别重复原词、未标记的多词族冲突以及词形归并前后总频次是否一致。今后扩充词库时，可借此避免静默覆盖或次数丢失。

## 新年寄语

祝新年快乐，愿2027年顺遂有成🎉
