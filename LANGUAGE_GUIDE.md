# Language Guide | 英语语言知识指南

**Word families, word forms and vocabulary learning for children and teenagers**

This guide is for teachers, parents and young English learners using Cambridge Vocabulary Lab. It explains the linguistic ideas behind the tool and how to turn its statistics into useful teaching decisions.

本指南面向教师、家长和青少年英语学习者，帮助大家理解词形、词族及词频分析的语言学原理，并将统计结果转化为有针对性的学习活动。

---

## 1. What is a word family? | 什么是词族？

A word family is a group of words connected by a shared base and related meanings. It can include inflected forms and transparent derived words. Researchers do not always draw the boundaries of families in exactly the same way: what counts as a useful family depends partly on how predictable its members are to a learner. [1]

词族（word family）指由共同的基础词及相关意义联系起来的一组词。它可以包含这个词的屈折变化和意义相关的派生词。词族的划分并非只有一种标准，也需要考虑词形关系对于学习者来说是否容易理解。

| Concept | 概念 | Example |
| --- | --- | --- |
| Base form / lemma | 原形／词元 | teach |
| Inflection | 屈折变化 | teaches, taught, teaching |
| Derivation | 派生构词 | teacher |
| Wider word family | 广义词族 | teach, teaches, taught, teaching, teacher, teachers |

**Inflection** changes the grammatical form of a word, for example tense, number or agreement. The core lexical meaning usually stays the same.

- walk → walks, walked, walking
- child → children

**Derivation** creates a related lexical item, often with a different word class or meaning.

- teach (verb) → teacher (noun)
- happy (adjective) → unhappy (adjective), happiness (noun)

屈折变化主要表达语法信息，如动词时态、人称、名词单复数等；派生构词则可以形成新的词汇单位，有时改变词性，有时改变词义。

The distinction matters: recognising `teach` does not automatically mean that a learner can spell `taught`, use `teacher` in a sentence, or understand every related word.

学生认识 teach，不代表已经掌握 taught 的拼写及用法，也不代表能够正确使用 teacher。因此，不能仅凭学生认识一个原词就认定整个词族已经掌握。

## 2. Why does morphology matter? | 为什么构词知识重要？

Morphological awareness means noticing and understanding meaningful parts of words. For younger learners, this can support:

- **Vocabulary connections:** link new, related forms to a familiar base instead of always starting from zero.
- **Reading and listening:** recognise familiar words in unfamiliar grammatical forms and use sentence context to interpret them.
- **Spelling and grammar:** understand patterns such as study → studied, and learn exceptions such as go → went.
- **Speaking and writing:** choose the form that fits the sentence, not merely recognise its meaning.

构词意识（morphological awareness）是发现并理解单词内部有意义的组成部分及其相互关系的能力。对儿童青少年而言，它有助于：

- **建立词汇联系：** 用熟悉的基础词理解相关新词，减少孤立记忆。
- **提高识别能力：** 在阅读和听力中识别已学单词的不同词形，并结合语境理解。
- **巩固拼写和语法：** 理解规则变化和常见不规则变化。
- **促进语言输出：** 不只知道词义，还能根据句子选用正确的词形。

Research on school-age children suggests that explicit morphology instruction can help with vocabulary, spelling and word decoding. [2] A more recent review of primary-school children found benefits for word-level reading and spelling, especially for taught words, while evidence for broader reading comprehension was unclear. [3] These findings support including word-form instruction alongside phonics, listening, reading and meaningful language use; they do not establish that memorising word families alone improves exam scores.

关于学龄儿童的研究提示，明确教授构词规律能够帮助部分词汇、拼写和单词解读能力的发展。[2] 一项针对英语国家小学生的较新研究也发现阅读单词和拼写方面存在一定益处，但对整体阅读理解的促进效果仍不明确。[3] 因此，词族学习可以作为综合语言教学的一部分，而不能替代自然拼读、听读输入和真实的语言运用，更不能据此保证考试提分。

## 3. Receptive and productive knowledge | 接受性与产出性词汇

Knowing a word has different dimensions.

| Learning goal | 学习目标 | Example task |
| --- | --- | --- |
| Recognise in reading | 阅读认读 | Understand what *went* means in a story. |
| Recognise in listening | 听力识别 | Hear *went* and connect it to past movement. |
| Retrieve in speech | 口语输出 | Say “I went to the library.” |
| Spell and use in writing | 写作运用 | Write *went*, not *goed*, in a past-tense sentence. |

A word appearing frequently in a reading passage is not necessarily a word a child must actively produce in writing. Teaching priorities also depend on learning stage, meaning, usefulness, pronunciation, grammar and the learner's current needs.

阅读中频繁出现的词，并不一定要求学生在写作中主动使用。教学优先级还要依据学生的学习阶段、词义、实用性、发音、语法及当前能力来判断。

## 4. Turn corpus observations into teaching | 如何将词频结果用于教学

Try this short activity with materials that the teacher is permitted to use:

1. Choose one short reading text or listening transcript.
2. Search a familiar base word. Inspect the forms that really occur in the selected text.
3. Read or listen to one example in its original context. Ask: What has changed in meaning or grammar?
4. Practise one simple recognition task and one output task. For example, identify `visited` in a passage, then complete “Last Saturday, I ___ my grandmother.”
5. Revisit the same family later in a different passage. Check recognition and production separately.

教师可以先选择一篇有权使用的短文本，搜索一个学生认识的原词，观察其中实际出现过的词形；再回到原文，帮助学生理解这个词的语法或词义变化，最后用一道认读题和一道输出题进行巩固。

以仓库中的原创阅读示例为例，运行：

```sh
python vocab_lab.py --reading examples/reading.txt --listening examples/listening.txt --search visit
```

The sample contains both `visit` and `visited` in its reading text. The tool reports the observed spellings and each count; it does not claim that every occurrence has the same grammatical function. In fact, *After the visit* and *Our class visited a small museum* use related words in different grammatical roles.

示例阅读文本中出现了 visit 和 visited。程序能够统计各词形及词频；教师仍需区分 *After the visit* 中的名词用法与 *Our class visited a small museum* 中的动词过去式。

## 5. What the project does and does not do | 工具的边界

Cambridge Vocabulary Lab currently:

- counts word forms in user-provided reading and listening texts;
- optionally groups selected, known inflections using an editable lexicon;
- searches for observed candidate spellings and flags listed ambiguous forms;
- retains individual word-form counts and source information.

It does **not** provide full context-sensitive morphological analysis, merge all wider derivational families, assign official Cambridge exam requirements, or diagnose a student's vocabulary mastery. Coverage is limited; for an unknown word, the tool may report only its exact spelling. Review ambiguous results against the original text.

The wider concept of a word family is useful for teaching; the project's grouping algorithm deliberately uses a narrower, auditable approach.

本项目目前支持阅读、听力词频统计、部分已知屈折词形归并、变形词形搜索和歧义标记；它暂时不能自动分析所有语境、覆盖全部派生词族，也不会给出官方剑桥英语考试词汇要求或判定学生是否已掌握某词。

请把数据视为教学判断的依据之一，而不是最终结论。教师应结合学生的实际表现来确定理解、听辨、拼写或主动表达的学习要求。

## References | 参考文献

1. Bauer, L., & Nation, P. (1993). [Word Families](https://doi.org/10.1093/ijl/6.4.253). *International Journal of Lexicography, 6*(4), 253–279.
2. Goodwin, A. P., & Ahn, S. (2013). [A Meta-Analysis of Morphological Interventions in English: Effects on Literacy Outcomes for School-Age Children](https://doi.org/10.1080/10888438.2012.689791). *Scientific Studies of Reading*.
3. Colenbrander, D., et al. (2024). [The Effects of Morphological Instruction on Literacy Outcomes for Children in English-Speaking Countries: A Systematic Review and Meta-Analysis](https://doi.org/10.1007/s10648-024-09953-3). *Educational Psychology Review, 36*, Article 119.

The classroom activities above are pedagogical suggestions, not official Cambridge assessment guidance.
