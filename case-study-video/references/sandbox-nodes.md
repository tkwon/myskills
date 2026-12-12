# Sandbox nodes and the desk animation engine

## Building a sandbox node

- Create it with `creative_add_flow_node`, declaring assets as kinds only (`{"engine":{"kind":"text"},"desk":{"kind":"image"},…}`), and the output as `{"filename":"out.mp4","content_schema":{"type":"video"}}`.
- Wire each input afterwards with `creative_connect_flow_nodes` and `target_port` set to the asset key.
- Inside the script, image, video and audio assets arrive as `$KEY` (upper case) and text assets as `$KEY_FILE`.
- At most 20 inputs and one output in `$OUT`. Descriptions must be 200 characters or fewer.
- Edit a node with `creative_update_node` passing `model_parameters` (description, script, size, timeout_seconds) **without** `model_id`. Passing `model_id` can reset the node's inputs.

Node script pattern:

```bash
set -euo pipefail
export SC=1.0 CRF=20        # final render: SC=1.5 CRF=15
cat "$ENGINE_FILE" > "$TMP/e.py"
cat >> "$TMP/e.py" <<'PYEOF'
desk=cover(load('DESK'))
cov=fitw(trim(load('COVER')),340)
st,ds,total=voice(['V1','V2'],gap=0.8,extra={'end':2.5})
sp=[S(cov,carry_in(cov,st[1]+0.4,640,380)+[K(total-.6,640,380),K(total-.2,640,380,1,0,0)],z=2)]
render(total,[(0,desk)],sp,OUTD+'/out.mp4')
PYEOF
cd "$TMP"; python3 "$TMP/e.py"
```

Engine reference (`scripts/engine.py`):
- **Grid and size:** positions are on a 1280×720 grid. Sizes passed to `fitw`, `fith`, `padsprite`, `textimg` and `stampimg` are grid units; the images they return are real pixels. Divide `.width` and `.height` by `SC` before using them in a position (for example, flush to the right edge is `1280 - img.width/SC/2`).
- **Keyframes:** `K(t,x,y,scale,rot,alpha)` makes a keyframe; `S(img,keyframes,z,reveal,glow)` makes a sprite.
- **Rendering:** `render(total,bgs,sprites,out)` writes the video. Each background entry is `(t, image_or_Clip, fade)`.
- **Helpers:** `carry_in`, `voice`, `Clip`, `cover`, `trim`, `comps`, `framecut`, `patch`, `arrow_boxes`, `stages`, `screen_on`, `textimg`, `stampimg` and `comp`.

## Costs and gotchas

- Veo `veo-3.1-generate-001` rejects an `enhance_prompt` parameter.
- The sandbox timeout tops out at 180 s. A 52 s scene at 1080p fits.
- Running a node always renders from the latest generation of each input node.
