---
name: case-study-video
description: Use when the user wants a client case-study or promo video ("make a case study video for <client>", "YouTube video about what we built for <client>") made in ElevenLabs as a photoreal top-down desk animation narrated by their voice clone. Covers gathering the client story, script and scenes, graphics, voiceover, scene snippets, assembly, a final 1080p/4K upscale, and keeping the script and change history in a Google Doc.
---

# Case-study video

Builds a 2–3 minute case-study promo for one of the user's agency clients (first made for Planefax). Look: a photoreal top-down desk; objects (magazines, papers, tablets, cards, paper airplanes) slide, flip and fly in on their own; the owner appears only as a framed photo on the desk and as his ElevenLabs voice clone. Everything lives in one ElevenLabs flow; the script and every change live in one Google Doc.

Work at **720p while ideating** and only render at 1080p and upscale at the very end (stage 8). Credits matter: generate **one take** of each image or voice line unless the user asks for more, and price anything expensive with `estimate_only` first.

## Stage 0: set up

1. Create one ElevenLabs flow (`creative_create_flow`) named "<Client> case study video" and pass its `flow_id` to every call.
2. Find the owner's voice with `creative_list_voices` (for Tom: "Tom Clone"). Never guess a voice_id.
3. Create the Google Doc for the script and history with the Google Docs/Drive connector, or use the one the user gives. Sections: the outline (one section per scene with its voiceover lines, visuals and rough timecodes), production notes, the image list, and a final **Build status and change log** section.
4. Put `scripts/engine.py` into a text node ("Desk animation engine"). Every scene node reads it.

## Stage 1: gather information

Ask for, or read from what the user shares:
- What the client sells and to whom (products, how each is priced).
- The old process: who did what, which tools (phone calls, old CRM, email tools), where it hurt.
- What the agency built: self-serve flows, approvals, automation, payments, dashboards.
- Results with real numbers (time per task, hours saved, cost or maintenance cut, productivity), plus any extras built.
- Screenshots of the new platform, logos, the owner's photo, and the call to action (site URL).

Rules that always apply:
- **Phone numbers:** only 555-0100 to 555-0199 in anything generated. The client's own published number is allowed if the user says so.
- **Anonymize screenshots:** no real customer names, emails or phones; use made-up names and example.com emails; no real aircraft tail or serial numbers (or equivalent identifiers).
- Nothing may look like an official government document (for example an FAA form). Style reports as the client's own.
- No named client staff unless the user asks. Hands only where they add something (see stage 5).

## Stage 2: script and scene breakdown

Write the voiceover as short spoken lines (V1, V2, …) grouped into 4–6 scenes, for example:
- A: intro and meet the client.
- B: the old way, then the segue to finding the agency (make the hand-off explicit, e.g. "They looked for help… Then they found <agency>.").
- C: our process (messy chart becomes a clean chart).
- D: what we built.
- E: results, growth, outro and call to action.

For each scene, write the visual beats against the lines. Put all of it in the Google Doc and let the user edit the wording before any voice is generated. When they change wording, re-read the doc and regenerate only the changed lines.

## Stage 3: graphics

Make an image list in the doc (what, where it appears, status), then generate:
- One image per item (`creative_generate_image`); regenerate only if it is wrong. Use gpt-image-2 when the image carries text.
- Cut-outs with `creative_edit_image` model `birefnet-v2-bg-removal`. For a framed photo, keep the original and crop to the frame in code (`framecut`), because background removal tends to cut the frame away.
- For several small objects, draw them in one image and split them with `comps()`.
- Check every image for rule breaks (real phone numbers, tail numbers, real names) and fix them with `creative_edit_image` (gpt-image-2.5-sunburst), then swap the fixed version in everywhere it is used.
- Build app screens as HTML from made-up data in a text node (rendered with `render-html` inside the sandbox), then put them on a tablet with `screen_on()`.

## Stage 4: voiceover

One TTS node per line with the owner's clone, one take each. A scene's lines are mixed by `voice()` in the engine, which returns start times you can time visuals to.

## Stage 5: scene snippets

One sandbox node per scene (model `eleven_sandbox`, size large, timeout 180). Read `references/sandbox-nodes.md` for the node script layout and wiring.

Animation guidance, learned the hard way:
- **No cut-out hands.** Floating or pasted-on hands looked fake; the user removed them. Let objects move on their own (`carry_in`, slides, flips, fades).
- **Arms reaching in** must run off the screen edge (one image of arms with sleeves past the edge, placed flush to that edge).
- **Real hand actions** such as drawing use Veo 3.1 (`veo-3.1-generate-001`, 6 s, 720p, `generate_audio` false, about 3,600 credits each), with start and end frames made in a sandbox node:
  - Build the start and end frames from the finished artwork, for example blank page → one compact cluster in a corner (`stages(m, pad, [0])` and `['small']`). Keep the cluster compact and connected, or the hand jumps between spots.
  - Prompt: locked-off overhead shot, one hand, ink appearing under the pen tip, every mark connected, the hand leaving at the end. Negative prompt: camera movement, second hand, drawings away from the pen.
  - Show the rest of the drawing as hand-free "time warp" jumps (1/3, 2/3, done) with a quick white flash and dissolve.
  - In the scene, play the clip as a background with `Clip(path, speed)`.
- To have a hand finish a drawing, erase part of the finished art with `patch()` (or `arrow_boxes()` for arrows) and use that as the Veo start frame.
- **QA every render** with a contact-sheet node (`scripts/contact_sheet.sh`) and look at it with `creative_get_generations` before reporting. The local shell cannot download ElevenLabs files.

## Stage 6: assemble

Run a join node with `scripts/join_scenes.sh`. It applies half-second crossfades and encodes once at CRF 16, rather than recompressing everything a second time.

## Stage 7: review loop and history

- Show the user all snippets (`creative_show_flow_results` with the latest session of each scene) and take changes **per snippet**.
- **Do not rebuild the full video until the user says so.**
- After each round, update the Google Doc: the scene visuals, the image list and a dated change-log entry saying what changed and why, with credits spent on paid generations. Edit with `replaceAllText` where possible. A full `read_doc` is too big for the context, so it is saved to a file; parse it with python (find the `body` key) to get paragraph text and indices.

## Stage 8: final quality

1. Re-render every scene at 1080p by adding `export SC=1.5 CRF=15` at the top of each scene script (positions stay on the 1280×720 grid), then run the join node again.
2. Offer a Topaz upscale of the final cut (`topaz-video-upscale-v2`, `upscale_factor` 2 for 4K):
   - Price it with `estimate_only` and compare against `account_get_usage` (remaining = character_limit − character_count).
   - For a 2:28 cut, Starlight Fast 2 estimated about 90,000 credits but charged about 45,000; Proteus estimated about 36,000.
   - Let the user pick the model. Upscale only the finished cut; a later scene change means upscaling again.
3. Log the final render and the upscale in the doc.

## Reference

Read `references/sandbox-nodes.md` before building or editing a scene node. It covers how to declare and wire sandbox nodes, the node script pattern, the `scripts/engine.py` API (the 1280×720 grid and the `SC` scale), and cost notes and gotchas.
