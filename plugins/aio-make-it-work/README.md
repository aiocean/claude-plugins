# Make it work. Make it right. Make it fast later.

Use this skill to assess a product and its architecture together, decide what to do first, and make a plan for each feature. The skill distinguishes observed behavior from inferences and open questions. It also explains which work to stop and what evidence would justify revisiting it.

```text
/plugin marketplace add aiocean/claude-plugins
/plugin install aio-make-it-work@aiocean-plugins
```

## Try it

```text
/aio-make-it-work:aio-make-it-work Đánh giá app hiện tại.
/aio-make-it-work:aio-make-it-work Plan offline drafts and recovery after a failed send.
```

An assessment stays read-only. It leads with the highest-impact gap, connects each finding to the code that owns the behavior, and ends with an ordered plan. For implementation requests the skill follows the requested scope through verification. Performance work can wait until an actual constraint warrants it.

[Skill](skills/aio-make-it-work/SKILL.md) · [Nguyên văn bài viết và tài liệu tham khảo](skills/aio-make-it-work/references/make-it-work.md)
