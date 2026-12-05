# AI Media Workflows — what I build

Independent creator building AI-assisted media production workflows with agent tooling. Everything below is designed, directed and reviewed by me, with AI agents doing the heavy lifting under my specs.

## 1. AI short-video pipeline (working)
A repeatable pipeline for vertical short videos: script and storyboard, first-frame image generation, per-shot video generation across multiple model accounts, frame-by-frame review against a written checklist (face consistency, adjacent-shot contrast, motion quality, final-cut audio check), and a unified BGM pass at merge time. Produced a finished 60-second explainer and multiple character dance clips.

## 2. One-click image console for ComfyUI (in progress)
A single-page console that hides ComfyUI node graphs behind presets: locked character reference images, template prompts with hard color/style constraints, seed-based reproducibility, a per-session generation cap, and automatic result return so outputs are never lost when a cloud GPU instance expires. Backend: a 48 GB cloud GPU running a Qwen image-editing workflow with dual reference images; face-lock consistency already validated in production runs.

## 3. X intelligence collector (working)
An agent-run collector that watches 60+ curated X accounts on a 45-minute cycle, deduplicates and ranks new posts, and pushes two daily digests plus instant alerts for high-heat and time-sensitive posts to Telegram. Live since December 2026.

## 4. Novel production pipeline (working)
A 169,000-character Chinese novel written and revised through a multi-agent pipeline (drafting agent, revision agents, human final review), with measured per-chapter word-count bands and dual-pass quality checks. Completed and entering a national writing contest in December 2026.

## What I want Grok for
Prototyping image and video generation (Grok API / Imagine) inside the pipelines above, and sharing build notes and results on X.
