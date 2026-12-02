"""The Starwilds: a colorful math-powered wizard adventure for Kate and Lola."""

from __future__ import annotations

import base64
import random
import time
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components


st.set_page_config(
    page_title="Jensen Dragon Masters",
    page_icon="🐉",
    layout="wide",
    initial_sidebar_state="collapsed",
)


MATH_LEVELS = {
    1: {"label": "Tiny sums", "max": 5, "kind": "add", "summary": "Addition · each number is picked from 0–5 (sum up to 10)"},
    2: {"label": "Little leaps", "max": 10, "kind": "add", "summary": "Addition · each number is picked from 0–10 (sum up to 20)"},
    3: {"label": "Meadow sums", "max": 15, "kind": "add", "summary": "Addition · each number is picked from 0–15 (sum up to 30)"},
    4: {"label": "Big bridges", "max": 20, "kind": "add", "summary": "Addition · each number is picked from 0–20 (sum up to 40)"},
    5: {"label": "First takeaways", "max": 20, "kind": "mixed", "summary": "Addition or subtraction · each number is picked from 0–20"},
    6: {"label": "Silver sums", "max": 25, "kind": "mixed", "summary": "Addition or subtraction · each number is picked from 0–25"},
    7: {"label": "Forest numbers", "max": 30, "kind": "mixed", "summary": "Addition or subtraction · each number is picked from 0–30"},
    8: {"label": "Crystal challenge", "max": 40, "kind": "mixed", "summary": "Addition or subtraction · each number is picked from 0–40"},
    9: {"label": "Wizard's workshop", "max": 50, "kind": "mixed", "summary": "Addition or subtraction · each number is picked from 0–50"},
    10: {"label": "Maldred's challenge", "max": 50, "kind": "subtract", "summary": "Subtraction · each number is picked from 0–50 (no negative answers)"},
}


# Compact selectors use explicit range + operation combinations. Keep the legacy
# levels for adventures already in progress and historical leaderboard rows.
MATH_COMBINATIONS = {}
for range_index, maximum in enumerate((5, 10, 20)):
    for operation_index, (symbol, kind) in enumerate((("+", "add"), ("−", "subtract"), ("+/−", "mixed"))):
        level_id = 101 + range_index * 3 + operation_index
        MATH_COMBINATIONS[(maximum, symbol)] = level_id
        MATH_LEVELS[level_id] = {
            "label": f"0–{maximum} · {symbol}", "max": maximum, "kind": kind,
            "summary": f"Numbers 0–{maximum} · {symbol}",
            "score_weight": (1, 2, 4)[range_index] + operation_index,
        }
DEFAULT_MATH_LEVEL = MATH_COMBINATIONS[(10, "+/−")]


WORLDS = [
    {"place": "Sunpetal Meadow", "boss": "Pebblehex", "dragon": "Emberwing", "subtitle": "The Lantern Meadow", "emoji": "🌼", "color": "#f5bd48", "hp": 50, "background": "world_meadow.webp", "element": "sun"},
    {"place": "Whispering Woods", "boss": "Bramblewyn", "dragon": "Briarclaw", "subtitle": "The Emerald Canopy", "emoji": "🌿", "color": "#47a772", "hp": 100, "background": "world_forest.webp", "element": "leaf"},
    {"place": "Moonstone Heights", "boss": "Gloam", "dragon": "Moonfang", "subtitle": "The Crystal City", "emoji": "💎", "color": "#9a78dc", "hp": 150, "background": "world_crystal.webp", "element": "ice"},
    {"place": "Stormglass Skylands", "boss": "Vexa Stormwhirl", "dragon": "Thunderwing", "subtitle": "The Cloud Kingdom", "emoji": "🌩️", "color": "#55a5df", "hp": 200, "background": "world_storm.webp", "element": "storm"},
    {"place": "Obsidian Realm", "boss": "Maldred", "dragon": "Nightfang", "subtitle": "Maldred's Dark Citadel", "emoji": "🌋", "color": "#bf668d", "hp": 250, "background": "world_obsidian.webp", "element": "shadow"},
]


GEAR = {
    "fire_breath": {"label": "FIRE", "name": "Fire Breath", "emoji": "🔥", "questions": 3, "damage": 25, "kind": "attack", "effect": "fire", "color": "#ff9a3c", "description": "Your dragon breathes a bright, swooshy stream of fire."},
    "dragon_shield": {"label": "Health Boost", "name": "Health Boost", "emoji": "❤️", "questions": 3, "damage": 0, "heal": 25, "kind": "heal", "effect": "heal", "color": "#65db8c", "description": "Restore 25 hearts, up to 100."},
    "ice_blast": {"label": "ICE", "name": "Ice Blast", "emoji": "❄️", "questions": 5, "damage": 50, "kind": "attack", "effect": "ice", "color": "#62d5f5", "description": "A chilly breath freezes the bad dragon in a swirl of snow."},
    "thunder_roar": {"label": "THUNDER", "name": "Thunder Roar", "emoji": "⚡", "questions": 7, "damage": 75, "kind": "attack", "effect": "electric", "color": "#ffe15b", "description": "A crackling shock leaps from dragon to dragon."},
    "starfire": {"label": "STARFIRE", "name": "Starfire Spiral", "emoji": "🌠", "questions": 10, "damage": 100, "kind": "attack", "effect": "star", "color": "#dc75ff", "description": "A mighty spiral of starlight sweeps across the sky."},
    "skyblade": {"label": "SWORD", "name": "Skyblade Sword", "emoji": "⚔️", "questions": 12, "damage": 150, "kind": "attack", "effect": "slash", "color": "#b28aff", "description": "The rider swings a shining sword through the clouds."},
}

TRAVEL_SECONDS = 2.8
ATTACK_INTRO_SECONDS = 3.0
ATTACK_INTERVAL_SECONDS = 4.4
ATTACK_HIT_OFFSET_SECONDS = 3.45
DEFEAT_ANIMATION_SECONDS = 2.4


CSS = """
<style>
/* Use local rounded system fonts; avoid a third-party font request during startup. */
:root { --ink:#302853; --purple:#6754b6; --soft:#f4f6ff; }
.stApp { background:radial-gradient(ellipse at 90% 0%,#fff0c5 0,transparent 28%),linear-gradient(180deg,#fffaf0 0%,#f5f5ff 48%,#effaff 100%); color:var(--ink); font-family:ui-rounded,"Trebuchet MS",system-ui,-apple-system,BlinkMacSystemFont,sans-serif; }
.block-container { max-width:1240px; padding-top:1.15rem; padding-bottom:3rem; }
h1,h2,h3,p,label,[data-testid="stMarkdownContainer"] { font-family:ui-rounded,"Trebuchet MS",system-ui,-apple-system,BlinkMacSystemFont,sans-serif; }
h1,h2,h3 { color:var(--ink); letter-spacing:-.025em; }
div.stButton > button { min-height:3rem; border-radius:16px; border:2px solid #dedbf0; color:#38315e; background:#fff; font-weight:900; box-shadow:0 4px 0 rgba(53,46,99,.09); transition:transform .14s ease,box-shadow .14s ease; }
div.stButton > button:hover { transform:translateY(-2px); border-color:#a18be6; color:#2e255e; box-shadow:0 6px 0 rgba(53,46,99,.12); }
div.stButton > button:disabled { color:#aaa8b7; background:#e7e6eb; border-color:#e0dfe6; box-shadow:none; }
[data-testid="stProgressBar"] > div > div { background:linear-gradient(90deg,#67d38b,#f7cb56); }
.hero { padding:2rem; border-radius:30px; color:white; background:linear-gradient(125deg,#39316e,#7055bd 58%,#a18ae6); box-shadow:0 13px 28px rgba(66,51,133,.17); margin:.25rem 0 1.15rem; }
.hero h1 { color:white!important; margin:.2rem 0 .45rem; font-size:2.35rem; }
.hero p { color:#f2edff; margin:.15rem 0; font-size:1.08rem; }
.map-topbar {display:flex;align-items:center;justify-content:space-between;gap:1rem;padding:.7rem 1rem;margin:.15rem 0 .35rem;border-radius:22px;color:#fff;background:linear-gradient(110deg,#38316a,#7055bd 65%,#9b83df);box-shadow:0 7px 18px #44357933;}
.map-topbar h1 {color:#fff!important;font-size:clamp(1.15rem,2.5vw,1.7rem);margin:0;}
.map-topbar p {margin:.1rem 0 0;color:#f1ebff;font-weight:700;font-size:.9rem;}
.map-level {padding:.2rem .55rem;border-radius:14px;background:#fff;color:#4d427d;font-weight:900;}
.eyebrow { text-transform:uppercase; letter-spacing:.13em; font-size:.75rem; font-weight:900; opacity:.82; }
.pill { display:inline-block; padding:.42rem .78rem; border-radius:999px; border:1px solid #e5e0f0; background:white; margin:.15rem .25rem .3rem 0; font-weight:900; color:#514a77; }
.home-card { min-height:160px; border-radius:24px; padding:1.1rem; border:1px solid #e5def3; background:linear-gradient(145deg,#fff,#f5f0ff); box-shadow:0 8px 20px rgba(48,44,94,.07); }
.st-key-home_kate button,.st-key-home_lola button { min-height:4rem!important; font-size:1.2rem!important; border:3px solid #cfc7e4!important; color:#292344!important; background:#fff!important; }
.st-key-home_kate [data-testid="stBaseButton-primary"],.st-key-home_lola [data-testid="stBaseButton-primary"] { border-color:#6b53b7!important; color:#302853!important; background:linear-gradient(140deg,#fff3bd,#fff)!important; box-shadow:0 0 0 4px rgba(107,83,183,.14),0 5px 0 rgba(53,46,99,.1)!important; }
.island-intro { color:#514d70; font-weight:800; margin:.35rem 0 .65rem; }
/* The map artwork is static SVG; actual Streamlit buttons are transparent, positioned hit areas over each castle. */
.st-key-globe_map { position:relative; isolation:isolate; height:min(72vh,760px); min-height:540px; overflow:hidden; border:7px solid white; border-radius:32px; box-shadow:0 16px 32px rgba(35,93,143,.2); background:linear-gradient(180deg,#67d1f2,#239fc9); margin:.35rem 0 .8rem; }
.st-key-globe_map .map-art { position:absolute; inset:0; width:100%; height:min(72vh,760px)!important; z-index:0; }
.map-art { color:#fff; }
.island-sand,.island-land { position:absolute; left:-3%; right:-3%; bottom:-8%; height:80%; clip-path:polygon(0 40%,7% 28%,14% 34%,21% 18%,29% 26%,37% 8%,45% 22%,53% 20%,61% 31%,69% 12%,77% 23%,85% 13%,93% 31%,100% 20%,100% 100%,0 100%); }
.island-sand { bottom:-11%; background:#e5c27b; z-index:0; }
.island-land { background:linear-gradient(145deg,#d8f2a1 0%,#a4e17f 38%,#72c97d 100%); z-index:1; }
.map-heading { position:absolute; top:2.5%; left:3.5%; font-size:clamp(1rem,2vw,1.45rem); font-weight:1000; letter-spacing:.13em; text-shadow:0 2px 4px #459db1; }
.map-cloud { position:absolute; z-index:4; color:#fff; font-size:2.8rem; filter:drop-shadow(0 3px 2px rgba(47,144,175,.2)); }
.map-cloud.one { left:35%; top:9%; }.map-cloud.two { right:12%; top:12%; }
.map-wave { position:absolute; z-index:4; color:#d2f8ff; font-size:2.1rem; letter-spacing:.3rem; white-space:nowrap; opacity:.8; }
.map-wave.one { left:3%; top:28%; }.map-wave.two { right:2%; bottom:6%; }
.map-peak { position:absolute; z-index:4; width:0; height:0; border-left:47px solid transparent; border-right:47px solid transparent; border-bottom:92px solid #a9c6e0; filter:drop-shadow(0 5px 0 white); }
.map-peak:after { content:''; position:absolute; left:-17px; top:12px; border-left:17px solid transparent; border-right:17px solid transparent; border-bottom:31px solid white; }
.map-peak.peak-a { left:10%; top:30%; transform:scale(.9); }.map-peak.peak-b { right:12%; top:22%; transform:scale(1.05); }
.map-tree { position:absolute; z-index:4; font-size:2.5rem; filter:drop-shadow(0 3px 2px rgba(37,94,61,.2)); }
.map-tree.tree-a { left:21%; bottom:19%; }.map-tree.tree-b { left:69%; bottom:26%; }.map-tree.tree-c { left:73%; bottom:18%; font-size:2rem; }
.map-river { position:absolute; z-index:2; left:36%; top:45%; width:17%; height:49%; border-left:13px solid #62c9e6; border-radius:50%; transform:rotate(7deg); opacity:.9; }
.map-castle { position:absolute; width:clamp(112px,18%,150px); height:155px; transform:translate(-50%,-50%); z-index:5; text-align:center; color:#304366; }
.map-castle-0 { left:12%; top:63%; }.map-castle-1 { left:31%; top:38%; }.map-castle-2 { left:50%; top:65%; }.map-castle-3 { left:69%; top:37%; }.map-castle-4 { left:88%; top:58%; }
.castle-building { position:absolute; width:104px; height:93px; left:50%; transform:translateX(-50%); top:23px; filter:drop-shadow(0 7px 3px rgba(51,89,63,.18)); }
.castle-wall { position:absolute; bottom:0; left:21px; width:62px; height:53px; background:linear-gradient(150deg,#fff1bd,#e7d6aa); border:4px solid #625783; border-bottom-width:5px; border-radius:5px 5px 0 0; }
.castle-tower { position:absolute; bottom:38px; width:33px; height:68px; background:linear-gradient(150deg,#fff0bd,var(--castle-color)); border:4px solid #625783; border-bottom:0; }
.castle-tower:before { content:''; position:absolute; left:-5px; top:-21px; width:35px; height:22px; background:var(--castle-color); border:4px solid #625783; clip-path:polygon(0 100%,50% 0,100% 100%); }
.castle-tower.left { left:7px; }.castle-tower.right { right:7px; }
.castle-roof { position:absolute; top:3px; left:33px; width:36px; height:55px; background:linear-gradient(160deg,#fff3c9,var(--castle-color)); border:4px solid #625783; border-radius:16px 16px 0 0; }
.castle-door { position:absolute; bottom:0; left:44px; width:17px; height:29px; background:#745540; border:3px solid #58486d; border-radius:11px 11px 0 0; }
.castle-window { position:absolute; top:31px; left:17px; width:10px; height:13px; background:#bdefff; border:2px solid #554b73; border-radius:7px 7px 1px 1px; }.castle-window.right { left:auto; right:17px; }
.castle-flag { position:absolute; right:12px; top:-20px; width:4px; height:30px; background:#55466f; }.castle-flag:after { content:''; position:absolute; top:0; left:3px; width:18px; height:11px; background:#ffd64e; clip-path:polygon(0 0,100% 50%,0 100%); }
.castle-number { position:absolute; left:55px; top:-6px; z-index:2; width:40px; height:40px; border:4px solid #5c5078; border-radius:50%; background:#fff; color:#342d61; font-size:1.2rem; line-height:32px; font-weight:1000; box-shadow:0 3px 0 rgba(40,38,74,.14); }
.castle-name { position:absolute; left:0; right:0; bottom:0; padding:.22rem .3rem; border:2px solid rgba(83,70,125,.2); border-radius:999px; background:rgba(255,255,255,.97); font-size:.72rem; line-height:1.1; font-weight:1000; color:#304366; box-shadow:0 3px 5px #3d795e55; }
.castle-start-hint { position:absolute; left:50%; top:calc(50% - 61px); z-index:8; transform:translateX(-50%); padding:.28rem .62rem; border:3px solid #fff; border-radius:999px; background:linear-gradient(135deg,#fff15e,#ffad3d); color:#39275f; box-shadow:0 4px 0 #8e5c43,0 0 20px 8px #ffe554aa; font-size:clamp(.63rem,1vw,.88rem); font-weight:1000; line-height:1.1; white-space:nowrap; animation:hint-bob .8s ease-in-out infinite alternate; }
.map-castle.locked { filter:grayscale(.8) saturate(.5); opacity:.72; }
.map-castle.open { filter:drop-shadow(0 0 16px #fff38b); animation:castle-glow 1.6s ease-in-out infinite alternate; }
.map-castle.open .castle-number { width:clamp(46px,4.8vw,58px); height:clamp(46px,4.8vw,58px); line-height:clamp(34px,3.8vw,46px); font-size:1.55rem; border:5px solid #fff; box-shadow:0 0 0 5px #ffda46,0 0 0 10px #fff8,0 0 32px 16px #ffca47cc; animation:start-number-pop .8s ease-in-out infinite alternate; }
.map-path {position:absolute;z-index:3;width:22%;border-top:8px dotted #fff0a0;filter:drop-shadow(0 3px 1px #5e9a6477);transform-origin:left center;}
.map-path.a {left:14%;top:53%;transform:rotate(-38deg)}.map-path.b {left:33%;top:49%;transform:rotate(39deg)}.map-path.c {left:52%;top:51%;transform:rotate(-39deg)}.map-path.d {left:71%;top:46%;transform:rotate(34deg)}
.map-castle.done .castle-flag:after { background:#74d58d; }
@keyframes castle-glow { to { filter:drop-shadow(0 0 22px #fff394); transform:translate(-50%,-52%) scale(1.035); } }
@keyframes start-number-pop { to { transform:translate(-50%,-50%) scale(1.17); } }
@keyframes hint-bob { to { transform:translate(-50%,-5px); } }
.st-key-globe_map [class*="st-key-castle_hit_"] { position:absolute!important; z-index:3; width:14%; height:24%; min-width:54px; }
.st-key-globe_map .st-key-castle_hit_0 { left:5%; top:51%; }
.st-key-globe_map .st-key-castle_hit_1 { left:24%; top:26%; }
.st-key-globe_map .st-key-castle_hit_2 { left:43%; top:53%; }
.st-key-globe_map .st-key-castle_hit_3 { left:62%; top:25%; }
.st-key-globe_map .st-key-castle_hit_4 { left:81%; top:46%; }
.st-key-globe_map [class*="st-key-castle_hit_"] button { width:100%; height:100%; min-height:0; color:transparent!important; background:transparent!important; border:2px solid transparent!important; box-shadow:none!important; padding:0!important; font-size:0!important; }
.st-key-globe_map [class*="st-key-castle_hit_"] button:hover { background:rgba(255,240,120,.18)!important; border:3px solid rgba(255,255,255,.85)!important; box-shadow:0 0 24px 10px rgba(255,239,116,.55)!important; }
.st-key-globe_map [class*="st-key-castle_hit_"] button:disabled { opacity:0!important; }
@media(max-width:900px) { .block-container { padding-left:.8rem!important; padding-right:.8rem!important; padding-top:.55rem!important; } .st-key-globe_map { height:min(70vh,700px); min-height:500px; } .st-key-globe_map .map-art {height:min(70vh,700px)!important;} .map-castle { transform:translate(-50%,-50%) scale(.9); } .map-heading {font-size:1.05rem} .st-key-globe_map [class*="st-key-castle_hit_"] { min-width:44px; height:22%; } .map-cloud {font-size:2rem} .map-peak { transform:scale(.75)!important; } }
@media(max-width:600px) { .st-key-globe_map { min-height:470px;height:64vh; } .st-key-globe_map .map-art {height:64vh!important;} .map-castle { transform:translate(-50%,-50%) scale(.74); } .castle-name {font-size:.9rem;padding:.35rem;} }
.battle-shell { border-radius:30px; border:2px solid white; background:linear-gradient(145deg,#fff,#f8f5ff); box-shadow:0 12px 28px rgba(49,42,95,.1); padding:1rem; }
.battle-title { color:#51497a; font-size:1.05rem; font-weight:900; }
.battle-arena { --sky1:#b9eeff; --sky2:#72d6e9; --ground:#89d27f; position:relative; overflow:hidden; min-height:500px; border-radius:28px; border:5px solid white; box-shadow:inset 0 0 0 2px rgba(255,255,255,.45),0 12px 26px rgba(43,43,93,.15); background:radial-gradient(ellipse at 52% 48%,#fff8b655 0 15%,transparent 45%),linear-gradient(180deg,var(--sky1),var(--sky2) 60%,var(--ground) 60%,#5fb978); padding:1rem; }
.battle-arena:before { content:'☁️'; position:absolute; top:12%; left:7%; font-size:2.7rem; opacity:.75; }
.battle-arena:after { content:'✦　✧　✦'; position:absolute; top:13%; right:7%; color:#fff5a9; font-size:1.3rem; letter-spacing:.7rem; }
.battle-arena.woods { --sky1:#b7e6be; --sky2:#62b98b; --ground:#54985e; background:radial-gradient(ellipse at 50% 55%,#f6ffb533 0 20%,transparent 55%),linear-gradient(180deg,var(--sky1),var(--sky2) 60%,var(--ground) 60%,#386c47); }
.battle-arena.caves { --sky1:#7465bc; --sky2:#514786; --ground:#38335e; background:radial-gradient(ellipse at 50% 55%,#ff83f155 0 13%,transparent 47%),linear-gradient(180deg,var(--sky1),var(--sky2) 60%,var(--ground) 60%,#282541); }
.battle-arena.sky { --sky1:#b7e9ff; --sky2:#82c9f2; --ground:#d5f4ff; background:radial-gradient(ellipse at 50% 55%,#fffcc877 0 14%,transparent 48%),linear-gradient(180deg,var(--sky1),var(--sky2) 60%,var(--ground) 60%,#78b4da); }
.battle-arena.tower { --sky1:#393759; --sky2:#61528f; --ground:#393554; background:radial-gradient(ellipse at 50% 56%,#ec75c344 0 14%,transparent 48%),linear-gradient(180deg,var(--sky1),var(--sky2) 60%,var(--ground) 60%,#25243a); }
.arena-backdrop {position:absolute;inset:12% 0 23%;z-index:1;pointer-events:none;}
.arena-backdrop:before {content:'';position:absolute;left:-7%;right:-7%;bottom:-28%;height:65%;border-radius:55% 55% 0 0 / 78% 78% 0 0;background:linear-gradient(180deg,#ffffff22,#2b674433);}
.arena-prop {position:absolute;font-size:clamp(2.5rem,7vw,5rem);filter:drop-shadow(0 5px 3px #30304455);opacity:.78;animation:prop-float 4s ease-in-out infinite;}
.arena-prop.one {left:8%;bottom:3%;}.arena-prop.two {right:8%;bottom:8%;animation-delay:-2s;}
.battle-arena.caves .arena-prop {filter:drop-shadow(0 0 18px #c39aff);}
.battle-arena.tower .arena-prop {filter:drop-shadow(0 0 14px #f29bdf);}
.battle-arena.caves .arena-prop,.battle-arena.tower .arena-prop {opacity:.52;}
.duel { position:absolute; left:5%; right:5%; bottom:7%; height:74%; display:flex; align-items:flex-end; justify-content:space-between; z-index:2; }
.character { width:36%; height:100%; position:relative; display:flex; flex-direction:column; align-items:center; justify-content:flex-end; }
.character.player-character { animation:hero-bob 2.3s ease-in-out infinite; }
.character.player-character.attacking { animation:hero-lunge .82s cubic-bezier(.2,.8,.3,1) 1; }
.character.boss { animation:boss-bob 2.8s ease-in-out infinite; }
.character.boss.hurt { animation:enemy-flinch .58s ease-in-out 1,boss-bob 2.8s ease-in-out infinite; filter:saturate(.68); }
.character.boss.hurt .sprite {animation:sprite-flinch .58s ease-in-out 1;filter:drop-shadow(0 0 15px #ffd064) saturate(.65);}
.sprite { width:min(100%,205px); height:78%; overflow:visible; filter:drop-shadow(0 9px 7px rgba(32,31,67,.2)); }
.char-name { background:rgba(255,255,255,.88); padding:.18rem .55rem; border-radius:999px; font-size:.86rem; color:#322c56; font-weight:900; margin-top:.1rem; }
.head-health { position:absolute; top:0; width:90%; text-align:center; z-index:5; }
.head-health b { display:block; color:white; text-shadow:0 2px 4px #392f63; font-size:.8rem; }
.health-track { height:12px; border:2px solid white; border-radius:99px; background:#5b3449; overflow:hidden; box-shadow:0 2px 5px rgba(37,31,75,.25); }
.health-fill { display:block; height:100%; border-radius:99px; background:linear-gradient(90deg,#68dd75,#a9ef6b); transition:width .35s ease; }
.boss .health-fill { background:linear-gradient(90deg,#ff727a,#f7be54); }
.spell-projectile {position:absolute;left:27%;top:51%;z-index:4;font-size:2.7rem;filter:drop-shadow(0 0 16px #fff5a7);animation:projectile .65s cubic-bezier(.2,.85,.25,1) 1 forwards;}
.spell-impact { position:absolute; left:76%; top:42%; transform:translate(-50%,-50%); z-index:4; font-size:clamp(3rem,7vw,5.2rem); filter:drop-shadow(0 0 18px #fff5a7); animation:impact .85s ease-out 1 forwards; }
.boss-hurt { position:absolute; top:18%; right:6%; z-index:5; color:#fff4e8; font-size:1.5rem; font-weight:1000; text-shadow:0 3px 4px #5c315b; animation:damage-pop .85s ease-out 1 forwards; }
.arena-caption { position:absolute; z-index:1; left:0; right:0; top:5%; color:white; text-align:center; font-weight:900; text-shadow:0 2px 5px #474075; }
@keyframes hero-bob { 0%,100% { transform:translateY(0); } 50% { transform:translateY(-8px); } }
@keyframes hero-lunge {0%{transform:translateX(0) translateY(0)}35%{transform:translateX(48%) translateY(-36px) rotate(9deg)}70%{transform:translateX(34%) translateY(-12px) rotate(3deg)}100%{transform:translateX(0) translateY(0)}}
@keyframes sprite-flinch {0%,100%{transform:translateX(0) rotate(0)}20%{transform:translateX(-13px) rotate(-9deg)}55%{transform:translateX(12px) rotate(7deg)}80%{transform:translateX(-5px) rotate(-3deg)}}
@keyframes projectile {0%{opacity:0;transform:translate(0,0) scale(.5) rotate(0)}20%{opacity:1}80%{opacity:1}100%{opacity:0;transform:translate(420%, -35%) scale(1.7) rotate(420deg)}}
@keyframes prop-float {0%,100%{transform:translateY(0)}50%{transform:translateY(-10px)}}
@keyframes boss-bob { 0%,100% { transform:translateY(0) rotate(0); } 50% { transform:translateY(-5px) rotate(1deg); } }
@keyframes enemy-flinch { 0%,100% { transform:translateX(0) rotate(0); } 25% { transform:translateX(-11px) rotate(-7deg); } 60% { transform:translateX(9px) rotate(6deg); } }
@keyframes impact { 0% { opacity:.2; transform:translate(-50%,-50%) scale(.35) rotate(-30deg); } 35% {opacity:1;transform:translate(-50%,-50%) scale(1.2) rotate(18deg)} 100% {opacity:0;transform:translate(-50%,-50%) scale(1.5) rotate(35deg)} }
@keyframes damage-pop { 0% { opacity:0; transform:translateY(18px) scale(.7); } 35% {opacity:1;transform:translateY(-10px) scale(1.1)} 100% {opacity:0;transform:translateY(-25px) scale(1.15)} }
.spell-pick { min-height:94px; border-radius:19px; padding:.75rem; border:1px solid #e6dff2; background:linear-gradient(140deg,#fff,#f5f1ff); margin:.25rem 0 .25rem; }
.spell-pick .spell-title { font-size:1rem; font-weight:1000; color:#352e64; }
.spell-pick .spell-detail { font-size:.84rem; color:#6a6480; line-height:1.3; }
.spell-chip { display:inline-block; padding:.22rem .55rem; border-radius:999px; background:#fff2c7; color:#65501c; font-weight:900; font-size:.8rem; margin-top:.3rem; }
@keyframes spell-ready { 50% { box-shadow:0 0 0 6px rgba(255,210,73,.12),0 5px 0 rgba(82,61,23,.1)!important; } }
.challenge-card { border-radius:26px; padding:1.3rem; background:linear-gradient(135deg,#fff,#f2edff); border:2px solid white; box-shadow:0 12px 28px rgba(51,42,99,.11); text-align:center; margin:.6rem 0 1rem; }
.challenge-math { font-size:3rem; font-weight:1000; color:#30285f; padding:.6rem; }
.challenge-finish { border-radius:25px; background:linear-gradient(130deg,#fff0b9,#fff,#e4fbe9); padding:1.2rem; text-align:center; font-weight:900; }
.leaderboard-hero { padding:1.2rem 1.5rem; border-radius:26px; color:#fff; background:linear-gradient(110deg,#30295e,#684cb2 62%,#a575dc); box-shadow:0 10px 25px #3b2b6633; margin:.2rem 0 1rem; text-align:center; }
.leaderboard-hero h1 { color:#fff!important; margin:.15rem 0; font-size:clamp(1.7rem,4vw,2.5rem); }
.leaderboard-hero p { color:#f7edff; margin:0; font-weight:800; }
.leaderboard-summary { border-radius:23px; border:2px solid #fff; padding:.9rem; background:linear-gradient(145deg,#fff,#f1eaff); box-shadow:0 8px 18px #4c39751a; text-align:center; min-height:115px; }
.leaderboard-summary .summary-value { display:block; font-size:clamp(1.15rem,2.2vw,1.7rem); font-weight:1000; color:#45347c; }
.leaderboard-summary .summary-label { color:#72648d; font-size:.82rem; font-weight:900; }
.leaderboard-table-title { margin:1.2rem 0 .45rem; font-size:1.3rem; font-weight:1000; color:#392e6d; }
.st-key-new_adventure button { min-height:3.5rem!important; border:3px solid white!important; background:linear-gradient(120deg,#ffe45f,#ffad48)!important; box-shadow:0 5px 0 #b9683a!important; font-size:1.05rem!important; }
.notice { padding:.8rem 1rem; border-radius:18px; background:#fff3c8; border:1px solid #efd77b; color:#56451d; font-weight:900; margin:.5rem 0; }
@media(max-width:700px) { .battle-arena { min-height:330px; } .duel { left:2%; right:2%; } .character { width:42%; } .sprite { width:100%; } .challenge-math { font-size:2.2rem; } }

/* Rich, original game artwork and large tablet-friendly play areas. */
.st-key-globe_map { --map-height:min(70vh,760px); height:var(--map-height)!important; min-height:var(--map-height)!important; }
.st-key-globe_map .map-art { inset:0; width:100%; height:var(--map-height)!important; min-height:var(--map-height)!important; background:url('/app/static/starwilds_map.webp') center/100% 100% no-repeat; }
.st-key-globe_map .map-art > :not(.map-castle) { display:none!important; }
.map-castle { width:14%; height:24%; transform:translate(-50%,-50%); z-index:4; color:#fff; pointer-events:none; }
.map-castle-0 { left:15%; top:56%; }.map-castle-1 { left:22%; top:18%; }.map-castle-2 { left:50%; top:57%; }.map-castle-3 { left:73%; top:16%; }.map-castle-4 { left:83%; top:48%; }
.castle-number { left:50%; top:50%; transform:translate(-50%,-50%); width:clamp(36px,4vw,50px); height:clamp(36px,4vw,50px); line-height:clamp(28px,3.3vw,42px); border:4px solid #fff; background:linear-gradient(145deg,#ffdc5e,#ff9f35); color:#382b67; box-shadow:0 4px 0 #59407b,0 0 0 4px #fff5; }
.castle-name { bottom:0; padding:.35rem .4rem; font-size:clamp(.58rem,1vw,.82rem); background:linear-gradient(135deg,#fff,#fff3ce); border:2px solid #fff; box-shadow:0 4px 9px #28234b66; white-space:nowrap; }
.map-castle.locked { opacity:.82; filter:grayscale(.55) saturate(.72); }
.map-castle.open { opacity:1; filter:drop-shadow(0 0 15px #fff45f); animation:castle-glow 1.5s ease-in-out infinite alternate; }
.map-castle.done .castle-number { background:linear-gradient(145deg,#8cf5a9,#42c978); }
.st-key-globe_map [class*="st-key-castle_hit_"] { position:absolute!important; z-index:6; width:clamp(84px,16%,165px)!important; height:clamp(120px,24%,170px)!important; min-width:0!important; transform:translate(-50%,-50%)!important; }
.st-key-globe_map .st-key-castle_hit_0 { left:15%; top:56%; }.st-key-globe_map .st-key-castle_hit_1 { left:22%; top:18%; }.st-key-globe_map .st-key-castle_hit_2 { left:50%; top:57%; }.st-key-globe_map .st-key-castle_hit_3 { left:73%; top:16%; }.st-key-globe_map .st-key-castle_hit_4 { left:83%; top:48%; }
.st-key-globe_map [class*="st-key-castle_hit_"] button { display:block!important; width:100%!important; height:100%!important; min-height:100%!important; padding:0!important; color:transparent!important; font-size:0!important; border:2px solid transparent!important; border-radius:24px!important; background:transparent!important; box-shadow:none!important; }
.st-key-globe_map [class*="st-key-castle_hit_"] [data-testid="stButton"],.st-key-globe_map [class*="st-key-castle_hit_"] [data-testid="stButton"]>div,.st-key-globe_map [class*="st-key-castle_hit_"] [data-testid="stTooltipIcon"],.st-key-globe_map [class*="st-key-castle_hit_"] [data-testid="stTooltipHoverTarget"] { display:block!important; height:100%!important; min-height:100%!important; }
.st-key-globe_map [class*="st-key-castle_hit_"] button:hover { border:3px solid #fff!important; background:#ffe15b22!important; box-shadow:0 0 30px 12px #ffe15b99!important; }
.st-key-globe_map [class*="st-key-castle_hit_"] button:disabled { opacity:0!important; pointer-events:none!important; }
.map-topbar { padding:.5rem .9rem; }
.battle-heading { margin:.1rem 0 .65rem; padding:.8rem 1.1rem; border-radius:22px; color:#fff; background:linear-gradient(110deg,#30295e,#6348a7 65%,#9b68dc); box-shadow:0 8px 18px #39315a33; }
.battle-heading .eyebrow { color:#ffe693; }
.battle-heading h1 { color:#fff!important; margin:.15rem 0; font-size:clamp(1.25rem,2.5vw,1.9rem); }
.battle-heading p { margin:0; color:#f4eaff; font-weight:800; }
.store-title { padding:.6rem .8rem; margin:.1rem 0 .55rem; border-radius:18px; color:#fff; background:linear-gradient(130deg,#d17c31,#f1ad42); box-shadow:0 4px 0 #b86635; font-size:1.2rem; font-weight:1000; text-align:center; }
.store-caption { margin:.1rem 0 .55rem; color:#524778; font-size:.83rem; font-weight:900; line-height:1.35; }
.new-spell-note { margin:.15rem 0 .65rem; padding:.75rem .6rem; border:3px solid #fff; border-radius:18px; color:#49336d; background:linear-gradient(135deg,#fff7a8,#ffc94f); box-shadow:0 0 0 4px #ffcb48aa,0 5px 0 #996742; text-align:center; font-size:.92rem; font-weight:1000; line-height:1.25; animation:new-spell-glow .9s ease-in-out infinite alternate; }
.battle-new-spell-banner { position:absolute; z-index:12; top:13%; left:50%; transform:translateX(-50%); width:min(90%,470px); padding:.65rem 1rem; border:4px solid white; border-radius:22px; color:#49336d; background:linear-gradient(135deg,#fff9b8,#ffca4f); box-shadow:0 7px 0 #946743,0 0 0 5px #ffdf57aa,0 0 32px 12px #ffe86f99; text-align:center; line-height:1.2; animation:new-spell-glow .9s ease-in-out infinite alternate; }
.battle-new-spell-banner strong { display:block; color:#633996; font-size:clamp(1rem,1.8vw,1.3rem); }
.battle-new-spell-banner span { display:block; margin-top:.15rem; font-size:clamp(.78rem,1.2vw,.98rem); font-weight:1000; }
.st-key-battle_arena { --arena-height:min(78vh,900px); position:relative!important; isolation:isolate; height:var(--arena-height)!important; min-height:560px!important; overflow:visible!important; margin:0!important; }
.st-key-battle_arena .battle-arena { position:absolute; inset:0; width:100%; height:var(--arena-height)!important; min-height:var(--arena-height)!important; padding:0; border:6px solid #fff; border-radius:30px; background:#362d5b url('/app/static/arena.webp') center/cover no-repeat; box-shadow:0 15px 34px #2f285044,inset 0 0 0 2px #fff8; }
.st-key-battle_arena .battle-arena:before { content:''; inset:0; top:0; left:0; width:auto; height:auto; border-radius:24px; background:linear-gradient(180deg,#10143335 0%,#1b153022 44%,#26132816 100%); opacity:1; font-size:0; }
.st-key-battle_arena .battle-arena:after { content:'✦  ✧  ✦'; top:15%; right:4%; color:#fff4a3; text-shadow:0 0 14px #ffdb55; animation:star-twinkle 1.7s ease-in-out infinite; }
.st-key-battle_arena .arena-caption { top:3%; z-index:4; font-size:clamp(.85rem,1.45vw,1.15rem); letter-spacing:.03em; }
.st-key-battle_arena .duel { left:11%; right:11%; bottom:2%; height:72%; align-items:flex-end; }
.st-key-battle_arena .character { width:34%; height:100%; }
.st-key-battle_arena .player-character { margin-right:auto; }
.st-key-battle_arena .boss { margin-left:auto; }
.st-key-battle_arena .sprite { display:block; width:130%; height:90%; max-width:none; flex-shrink:0; object-fit:contain; object-position:center bottom; filter:drop-shadow(0 10px 9px #17152a88); }
.st-key-battle_arena .hero-sprite { align-self:flex-start; background:url('/app/static/hero.webp') center bottom/contain no-repeat; transform:scale(.52); transform-origin:left bottom; }
.st-key-battle_arena .boss-sprite { align-self:flex-end; background:url('/app/static/maldred.webp') center bottom/contain no-repeat; transform-origin:right bottom; }
.st-key-battle_arena .boss-size-1 .boss-sprite { transform:scale(.52); }
.st-key-battle_arena .boss-size-2 .boss-sprite { transform:scale(.72); }
.st-key-battle_arena .boss-size-3 .boss-sprite { transform:scale(.94); }
.st-key-battle_arena .boss-size-4 .boss-sprite { transform:scale(1.22); }
.st-key-battle_arena .boss-size-5 .boss-sprite { transform:scale(1.62); }
.st-key-battle_arena .character.player-character { animation:hero-prowl 4s ease-in-out infinite; }
.st-key-battle_arena .character.player-character.attacking { animation:hero-lunge .82s cubic-bezier(.2,.8,.3,1) 1; }
.st-key-battle_arena .character.player-character.defeated { transform-origin:center bottom; animation:hero-disappear 2.4s cubic-bezier(.45,0,.9,.4) forwards; }
.st-key-battle_arena .character.boss { animation:boss-prowl 4.6s ease-in-out infinite; }
.st-key-battle_arena .character.boss.hurt .sprite { filter:drop-shadow(0 0 22px #ffe158) saturate(.7); animation:sprite-flinch .6s ease-in-out 1; }
.st-key-battle_arena .character.boss.defeated { transform-origin:center bottom; animation:boss-disappear 2.4s cubic-bezier(.45,0,.9,.4) forwards; }
.st-key-battle_arena .player-character .head-health { top:56%; width:100%; }
.st-key-battle_arena .boss-size-1 .head-health { top:56%; }
.st-key-battle_arena .boss-size-2 .head-health { top:46%; }
.st-key-battle_arena .boss-size-3 .head-health { top:35%; }
.st-key-battle_arena .boss-size-4 .head-health { top:20%; }
.st-key-battle_arena .boss-size-5 .head-health { top:-1%; }
.st-key-battle_arena .head-health b { font-size:clamp(.75rem,1.2vw,1rem); }
.st-key-battle_arena .health-track { height:16px; box-shadow:0 2px 8px #171329a8; }
.st-key-battle_arena .char-name { position:absolute; bottom:1%; font-size:clamp(.72rem,1.05vw,.95rem); box-shadow:0 4px 10px #19162d88; }
.st-key-battle_arena .enemy-attack { position:absolute; z-index:4; left:76%; top:52%; width:clamp(30px,4.2vw,46px); aspect-ratio:1; border:2px solid #ffd5ff; border-radius:50%; background:radial-gradient(circle at 32% 28%,#fff 0 7%,#ffc2ff 10%,#e45cff 31%,#a22de9 62%,#55129b 100%); box-shadow:0 0 12px #f4a0ff,0 0 28px #d454ff,0 0 48px #9b35ee88; animation:enemy-bolt 3.8s linear infinite; }
.st-key-battle_arena .enemy-attack-size-1 { top:76%; --bolt-drop:3vh; }
.st-key-battle_arena .enemy-attack-size-2 { top:68%; --bolt-drop:10vh; }
.st-key-battle_arena .enemy-attack-size-3 { top:59%; --bolt-drop:18vh; }
.st-key-battle_arena .enemy-attack-size-4 { top:49%; --bolt-drop:27vh; }
.st-key-battle_arena .enemy-attack-size-5 { top:39%; --bolt-drop:36vh; }
.st-key-battle_arena .enemy-attack:before { content:''; position:absolute; left:-50%; top:28%; width:70%; height:42%; border-radius:50%; background:linear-gradient(90deg,transparent,#f78affaa,#ffdbff); filter:blur(4px); transform:rotate(-18deg); }
.st-key-battle_arena .enemy-attack:after { content:'✦'; position:absolute; left:-18%; top:-24%; color:#fff; font-size:clamp(.75rem,1.2vw,1rem); text-shadow:0 0 8px #fff; }
.st-key-battle_arena .spell-projectile { left:26%; top:46%; font-size:4rem; animation:projectile .72s cubic-bezier(.2,.85,.25,1) 1 forwards; }
.st-key-battle_arena .spell-impact { left:77%; top:48%; font-size:5rem; }
.st-key-battle_arena .boss-hurt { top:26%; right:12%; font-size:2rem; }
.battle-warning { position:absolute; z-index:12; top:8%; right:3%; width:min(49%,520px); padding:.75rem 1rem; border:3px solid #fff; border-radius:22px; color:#49325b; background:linear-gradient(135deg,#fff7b8,#ffd270); box-shadow:0 8px 24px #39275b88,0 0 0 4px #ffd85e66; text-align:center; font-weight:1000; font-size:clamp(.9rem,1.45vw,1.16rem); animation:warning-pop .35s cubic-bezier(.2,.8,.2,1) both; }
.battle-warning span { display:block; font-size:.82em; color:#684a6d; margin-top:.12rem; }
.battle-winner { position:absolute; z-index:15; top:32%; left:14%; right:14%; padding:1.1rem; border:4px solid #fff; border-radius:28px; color:#51376d; background:linear-gradient(135deg,#fff7b8f5,#ffda6cf5); box-shadow:0 10px 30px #29203d88,0 0 0 6px #ffe77366; text-align:center; animation:winner-pop .55s cubic-bezier(.2,.9,.3,1.2) both; }
.battle-winner h2 { color:#62398f!important; margin:.1rem 0; font-size:clamp(1.45rem,3vw,2.25rem); }
.battle-winner p { margin:.15rem 0 0; color:#593c70; font-size:clamp(.85rem,1.4vw,1.05rem); font-weight:900; }
.battle-gameover { position:absolute; z-index:16; top:33%; left:15%; right:15%; padding:1.1rem; border:4px solid #fff; border-radius:28px; color:#563b67; background:linear-gradient(135deg,#f6e5ffef,#ffe0e9f5); box-shadow:0 10px 30px #29203d88,0 0 0 6px #f5b9ff66; text-align:center; animation:winner-pop .55s cubic-bezier(.2,.9,.3,1.2) both; }
.battle-gameover h2 { color:#804d9a!important; margin:.1rem 0; font-size:clamp(1.45rem,3vw,2.25rem); }
.battle-gameover p { margin:.15rem 0 0; color:#684c76; font-size:clamp(.85rem,1.4vw,1.05rem); font-weight:900; }
.gameover-stage { position:relative; display:flex; align-items:flex-end; justify-content:center; min-height:300px; height:min(44vh,460px); overflow:hidden; border:5px solid white; border-radius:28px; background:linear-gradient(180deg,#201d3866,#23173566),url('/app/static/arena.webp') center/cover; box-shadow:0 12px 28px #34234b33; }
.gameover-stage .gameover-hero { width:min(40vw,280px); height:86%; background:url('/app/static/hero.webp') center bottom/contain no-repeat; filter:drop-shadow(0 8px 10px #21132c99); transform-origin:center bottom; animation:hero-disappear 2.4s cubic-bezier(.45,0,.9,.4) forwards; }
.challenge-gameover { position:relative; inset:auto; max-width:680px; margin:.8rem auto; }
.st-key-game_over_home_challenge { max-width:420px; margin:auto; }
.st-key-battle_arena .st-key-defeat_continue { position:absolute!important; z-index:18; width:min(64%,360px)!important; left:50%!important; bottom:10%!important; transform:translateX(-50%)!important; }
.st-key-battle_arena .st-key-defeat_continue button { min-height:3.6rem!important; border:3px solid white!important; color:#523563!important; background:linear-gradient(120deg,#ffe45f,#ffac48)!important; box-shadow:0 5px 0 #b9683a,0 0 20px #ffe35c!important; font-size:1.05rem!important; }
.st-key-battle_arena .st-key-game_over_home { position:absolute!important; z-index:18; width:min(64%,360px)!important; left:50%!important; bottom:10%!important; transform:translateX(-50%)!important; }
.st-key-battle_arena .st-key-game_over_home button,.st-key-game_over_home_challenge button { min-height:3.6rem!important; border:3px solid white!important; color:#523563!important; background:linear-gradient(120deg,#f5d7ff,#ffc0d0)!important; box-shadow:0 5px 0 #98689c,0 0 20px #f6c3ff!important; font-size:1.05rem!important; }
.st-key-battle_arena [class*="st-key-battle_spell_"] { position:absolute!important; z-index:8; width:clamp(62px,12%,100px)!important; transform:translate(-50%,-50%)!important; }
.st-key-battle_arena .st-key-battle_spell_0 { left:26%; top:76%; }.st-key-battle_arena .st-key-battle_spell_1 { left:26%; top:65%; }.st-key-battle_arena .st-key-battle_spell_2 { left:26%; top:54%; }.st-key-battle_arena .st-key-battle_spell_3 { left:26%; top:43%; }
.st-key-battle_arena [class*="st-key-battle_spell_"] button { width:100%; min-height:clamp(70px,9vh,82px)!important; padding:.35rem!important; border:3px solid #fff!important; border-radius:20px!important; color:#382a5f!important; background:linear-gradient(145deg,#fffbe4,#ffe18b)!important; box-shadow:0 5px 0 #a77745,0 0 18px #ffe669!important; font-size:clamp(.68rem,1.05vw,.9rem)!important; line-height:1.08!important; white-space:normal!important; animation:spell-ready 1.8s ease-in-out infinite; }
.st-key-battle_arena [class*="st-key-battle_spell_"] button:hover { transform:translateY(-4px) scale(1.03)!important; }
.st-key-battle_arena [class*="st-key-battle_spell_"] button:disabled { opacity:.7!important; }
.spell-pick { min-height:unset; padding:.55rem .6rem; border-radius:16px; background:linear-gradient(145deg,#fff,#fff7df); box-shadow:0 4px 11px #49356013; }
.spell-pick.new-spell { border:3px solid #ffbe37!important; background:linear-gradient(135deg,#fff6a8,#ffe08a)!important; box-shadow:0 0 0 4px #ffc83d55,0 0 24px #ffca4caa!important; animation:new-spell-glow .9s ease-in-out infinite alternate; }
.spell-pick .spell-title { font-size:.9rem; }
.spell-pick .spell-detail { font-size:.73rem; }
.spell-chip { font-size:.7rem; line-height:1.2; }
.store-caption { font-size:.82rem; color:#61577d; font-weight:800; margin-bottom:.55rem; }
.challenge-heading { padding:.75rem 1rem; margin:.1rem 0 .55rem; border-radius:22px; color:#fff; background:linear-gradient(110deg,#30295e,#6348a7 65%,#9b68dc); }
.challenge-heading h1 { color:#fff!important; font-size:clamp(1.4rem,3vw,2rem); margin:.1rem 0; }
.challenge-heading p { color:#f7edff; margin:0; font-weight:800; }
.pressure-banner { position:relative; height:132px; overflow:hidden; border:3px solid #fff; border-radius:24px; margin:.3rem 0 .65rem; background:linear-gradient(110deg,#353056cc,#774277aa),url('/app/static/arena.webp') center 50%/cover; box-shadow:0 7px 20px #362e5b33; }
.pressure-label { position:absolute; top:9px; left:0; right:0; text-align:center; color:#fff; text-shadow:0 2px 5px #1f1836; font-weight:1000; font-size:.95rem; z-index:5; }
.pressure-hero,.pressure-boss { position:absolute; bottom:-17px; width:22%; height:115px; background-repeat:no-repeat; background-size:contain; background-position:center bottom; filter:drop-shadow(0 4px 4px #15132b88); }
.pressure-hero { left:8%; background-image:url('/app/static/hero.webp'); animation:hero-bob 1.4s ease-in-out infinite; }
.pressure-boss { right:8%; background-image:url('/app/static/maldred.webp'); animation:boss-bob 1.4s ease-in-out infinite; }
.pressure-bolt { position:absolute; z-index:3; left:72%; top:44%; width:28px; height:28px; border:2px solid #ffd5ff; border-radius:50%; background:radial-gradient(circle at 32% 28%,#fff 0 7%,#ffc2ff 10%,#e45cff 31%,#a22de9 62%,#55129b 100%); box-shadow:0 0 12px #f4a0ff,0 0 28px #d454ff; animation:enemy-bolt 3.8s linear infinite; }
.pressure-health { position:absolute; left:7%; bottom:5px; z-index:4; width:26%; color:#fff; font-size:.75rem; font-weight:1000; text-shadow:0 2px 5px #1e1639; }
.pressure-health .health-track { height:14px; }
.attack-flash { position:absolute; inset:0; pointer-events:none; background:#ef65e71c; animation:pressure-pulse 1.2s steps(2,end) infinite; }
.challenge-card { padding:.9rem 1rem; margin:.2rem 0 .5rem; }
.challenge-card h2 { margin:.1rem 0; font-size:1.4rem; }
.challenge-math { font-size:clamp(2.2rem,5vw,3.2rem); padding:.1rem; }
.question-box { padding:.7rem; border:3px solid #fff; border-radius:23px; background:linear-gradient(135deg,#fff,#fff5d6); box-shadow:0 7px 18px #53427c22; text-align:center; }
.question-caption { color:#735f9b; font-weight:1000; }
.st-key-challenge_hint_ button { min-height:2.8rem!important; }
.st-key-leave_challenge button { min-height:2.7rem!important; }
.challenge-answer-row button { min-height:4.4rem!important; font-size:1.7rem!important; border-color:#a995da!important; background:linear-gradient(145deg,#fff,#f1eaff)!important; }
.st-key-challenge_answers button { min-height:4.2rem!important; font-size:1.6rem!important; border-color:#a995da!important; background:linear-gradient(145deg,#fff,#f1eaff)!important; }
.hp-badge { color:#fff; }
@keyframes enemy-bolt { 0%,12% { opacity:0; transform:translate(0,0) scale(.6) rotate(0); } 22% {opacity:1;} 76% {opacity:1;transform:translate(-1050%,var(--bolt-drop,0px)) scale(1.35) rotate(330deg);} 100% {opacity:0;transform:translate(-1120%,calc(var(--bolt-drop,0px) + 3vh)) scale(.6) rotate(420deg);} }
@keyframes hero-prowl { 0%,100% { transform:translate(0,0) rotate(0); } 24% {transform:translate(7px,-7px) rotate(1deg);} 53% {transform:translate(22px,0) rotate(-1deg);} 78% {transform:translate(5px,-11px) rotate(1deg);} }
@keyframes boss-prowl { 0%,100% { transform:translate(0,0) rotate(0); } 26% {transform:translate(-8px,-6px) rotate(-1deg);} 58% {transform:translate(-24px,0) rotate(1deg);} 82% {transform:translate(-4px,-10px) rotate(-1deg);} }
@keyframes boss-disappear { 0% {opacity:1;transform:scale(1) rotate(0);filter:brightness(1);} 35% {opacity:1;transform:scale(.82) rotate(8deg);filter:brightness(1.5);} 70% {opacity:.65;transform:scale(.38) rotate(-16deg);filter:brightness(2);} 100% {opacity:0;transform:scale(0) rotate(30deg);filter:brightness(3);} }
@keyframes hero-disappear { 0% {opacity:1;transform:scale(1) rotate(0);} 30% {opacity:.92;transform:scale(.78) rotate(-7deg);} 70% {opacity:.45;transform:scale(.34) rotate(10deg);} 100% {opacity:0;transform:scale(0) rotate(22deg);} }
@keyframes warning-pop { from {opacity:0;transform:translateY(-12px) scale(.94);} to {opacity:1;transform:translateY(0) scale(1);} }
@keyframes winner-pop { from {opacity:0;transform:scale(.65) rotate(-3deg);} to {opacity:1;transform:scale(1) rotate(0);} }
@keyframes new-spell-glow { from {filter:brightness(1);box-shadow:0 0 0 3px #ffc83d44,0 0 12px #ffca4c88;} to {filter:brightness(1.13);box-shadow:0 0 0 6px #ffe24c99,0 0 28px #ffe24ccc;} }
@keyframes star-twinkle { 50% {opacity:.25; transform:scale(.8);} }
@keyframes pressure-pulse { 50% {background:#e147ea18;} }
@media(max-width:900px) {
  .block-container { padding-left:.7rem!important; padding-right:.7rem!important; padding-top:.45rem!important; }
  .st-key-globe_map { --map-height:min(68vh,700px); }
  .st-key-globe_map .map-art { background-size:100% 100%; }
  .map-castle { width:16%; height:23%; }
  .st-key-globe_map [class*="st-key-castle_hit_"] { width:clamp(88px,17%,150px)!important; height:clamp(120px,23%,160px)!important; }
  .st-key-battle_arena { --arena-height:min(74vh,780px); min-height:500px!important; }
  .store-title { padding:.45rem .4rem; font-size:1rem; }
  .store-caption { font-size:.74rem; }
  .new-spell-note { font-size:.8rem; padding:.58rem .35rem; }
  .battle-new-spell-banner { top:11%; width:94%; padding:.55rem .6rem; }
  .st-key-battle_arena [class*="st-key-battle_spell_"] button { font-size:.7rem!important; }
  .st-key-battle_arena [class*="st-key-battle_spell_"] button { min-height:80px!important; }
}
@media(max-width:600px) {
  .st-key-globe_map { --map-height:min(64vh,590px); }
  .map-topbar { align-items:flex-start; }
  .map-topbar p { font-size:.75rem; }
  .map-level { font-size:.75rem; white-space:nowrap; }
  .st-key-battle_arena { --arena-height:540px; min-height:540px!important; }
  .battle-heading { padding:.6rem .8rem; }
  .st-key-battle_arena .character { width:35%; }
  .st-key-battle_arena .duel { left:10%; right:10%; }
  .st-key-battle_arena [class*="st-key-battle_spell_"] { width:70px!important; }
  .st-key-battle_arena .st-key-battle_spell_0 { left:26%;top:76%; }.st-key-battle_arena .st-key-battle_spell_1 { left:26%;top:65%; }.st-key-battle_arena .st-key-battle_spell_2 { left:26%;top:54%; }.st-key-battle_arena .st-key-battle_spell_3 { left:26%;top:43%; }
  .battle-gameover { left:5%; right:5%; top:31%; padding:.75rem; }
  .gameover-stage { min-height:250px; height:38vh; }
  .gameover-stage .gameover-hero { width:60vw; }
  .pressure-label { font-size:.8rem; }
  .pressure-hero,.pressure-boss { width:28%; }
  .battle-warning { top:7%; right:3%; width:56%; padding:.55rem .65rem; font-size:.8rem; }
  .battle-winner { left:5%; right:5%; top:34%; padding:.75rem; }
}
</style>
"""


DRAGON_CSS = r"""
.drg-intro {display:flex;align-items:center;justify-content:space-between;gap:1rem;padding:.72rem 1rem;margin:.2rem 0 .45rem;border-radius:22px;color:#fff;background:linear-gradient(110deg,#302f6d,#6557be 62%,#31a8c4);box-shadow:0 8px 20px #40366d33}
.drg-intro h1 {color:#fff!important;font-size:clamp(1.25rem,2.4vw,1.8rem);margin:0}
.drg-intro p {color:#f6f3ff;margin:.15rem 0 0;font-weight:800;font-size:.92rem}
.drg-chip {padding:.42rem .75rem;border-radius:999px;background:#fff;color:#4d417f;font-weight:1000;white-space:nowrap}
.drg-select-note {padding:.48rem .78rem;border-radius:15px;background:#fff5ce;border:2px solid #ffdc68;color:#473b70;font-weight:900;margin:-.3rem 0 .5rem}
.drg-help {padding:.48rem .75rem;border-radius:15px;background:#e8faff;border:2px solid #a6e9f2;color:#375075;font-weight:900;text-align:center;margin:.15rem 0 .5rem}
.drg-map-wrap {height:min(70vh,740px);min-height:480px;position:relative;overflow:hidden;border:7px solid #fff;border-radius:30px;box-shadow:0 17px 34px #2577a944;background:#65cdf0}
.dragon-globe-art {position:absolute;inset:0;background-image:url('/app/static/dragon_world_globe.webp');background-size:cover;background-position:center;background-repeat:no-repeat}
.dragon-globe-art:after {content:'';position:absolute;inset:0;background:linear-gradient(180deg,#14395712 5%,transparent 35%,#083b4b13 100%);pointer-events:none}
.world-marker {position:absolute;z-index:2;width:clamp(105px,14vw,178px);min-height:88px;display:flex;flex-direction:column;align-items:center;justify-content:flex-start;transform:translate(-50%,-50%);text-align:center;filter:drop-shadow(0 5px 5px #18354266)}
.world-marker-0 {left:16%;top:64%}.world-marker-1 {left:34%;top:36%}.world-marker-2 {left:53%;top:29%}.world-marker-3 {left:72%;top:49%}.world-marker-4 {left:84%;top:70%}
.world-number {width:clamp(43px,5.2vw,62px);height:clamp(43px,5.2vw,62px);display:grid;place-items:center;border-radius:50%;border:4px solid #fff;background:linear-gradient(145deg,#fff,#fff3bb);color:#3c3678;font-weight:1000;font-size:1.55rem;box-shadow:0 0 0 4px #443a7066,0 5px 0 #483e7055}
.world-name {margin-top:.36rem;padding:.24rem .48rem;border:2px solid #fff;border-radius:999px;background:#fffefaed;color:#273964;font-weight:1000;font-size:clamp(.64rem,.95vw,.84rem);line-height:1.1;white-space:nowrap}
.world-marker.locked {filter:grayscale(.9) opacity(.76) drop-shadow(0 5px 5px #18354266)}
.world-marker.done .world-number {background:linear-gradient(145deg,#baffce,#54ca83);color:#155b42}
.world-marker.open .world-number {background:linear-gradient(145deg,#fff889,#ffb83e);box-shadow:0 0 0 5px #fff,0 0 0 10px #ffd13baa,0 0 32px 18px #ffdc4b;animation:world-pulse .75s ease-in-out infinite alternate}
.world-marker.open .world-name {border-color:#fff382;background:#fff8cd;color:#392958}
.world-start-hint {position:absolute;top:-31px;left:50%;transform:translateX(-50%);padding:.28rem .58rem;border:3px solid #fff;border-radius:999px;background:linear-gradient(130deg,#fff249,#ffad36);color:#33284f;font-weight:1000;font-size:clamp(.72rem,1.15vw,.94rem);white-space:nowrap;box-shadow:0 3px 0 #a56635,0 0 19px #fff46f;animation:hint-bob .7s ease-in-out infinite alternate}
.st-key-dragon_world_map {position:relative;isolation:isolate;height:min(70vh,740px);min-height:480px;overflow:hidden;border-radius:30px;margin:.1rem 0 .7rem}
.st-key-dragon_world_map [class*="st-key-world_hit_"] {position:absolute!important;z-index:5;width:clamp(100px,15vw,185px);height:clamp(100px,14vw,165px);min-height:0!important;transform:translate(-50%,-50%)}
.st-key-world_hit_0 {left:16%!important;top:64%!important}.st-key-world_hit_1 {left:34%!important;top:36%!important}.st-key-world_hit_2 {left:53%!important;top:29%!important}.st-key-world_hit_3 {left:72%!important;top:49%!important}.st-key-world_hit_4 {left:84%!important;top:70%!important}
.st-key-dragon_world_map [class*="st-key-world_hit_"] button {width:100%!important;height:100%!important;min-height:0!important;border:3px solid transparent!important;background:transparent!important;color:transparent!important;font-size:0!important;box-shadow:none!important;padding:0!important}
.st-key-dragon_world_map [class*="st-key-world_hit_"] button:hover {background:#fff2a421!important;border-color:#fff8!important;box-shadow:0 0 25px 12px #fff68a66!important}
.st-key-dragon_world_map [class*="st-key-world_hit_"] button:disabled {opacity:0!important}
@keyframes world-pulse {to{transform:scale(1.14);box-shadow:0 0 0 6px #fff,0 0 0 12px #ffd13baa,0 0 42px 22px #ffdc4b}}
.travel-screen {height:min(75vh,740px);min-height:500px;position:relative;overflow:hidden;border-radius:30px;border:6px solid white;box-shadow:0 18px 40px #3677a544;background:linear-gradient(180deg,#64c9f8,#c3f1ff 56%,#fff8dc);display:flex;align-items:center;justify-content:center}
.travel-screen:before,.travel-screen:after {content:'☁️';position:absolute;font-size:clamp(5rem,13vw,12rem);filter:drop-shadow(0 8px 12px #4066a533);opacity:.9;animation:cloud-fly 2.7s ease-in-out infinite}
.travel-screen:before {left:-5%;top:16%}.travel-screen:after {right:-5%;bottom:13%;animation-delay:-1.35s}
.travel-cloud {position:absolute;inset:-20%;background:radial-gradient(ellipse at 10% 50%,#fff 0 8%,transparent 17%),radial-gradient(ellipse at 35% 18%,#fff 0 10%,transparent 20%),radial-gradient(ellipse at 72% 75%,#fff 0 11%,transparent 21%),radial-gradient(ellipse at 88% 35%,#fff 0 9%,transparent 19%);animation:cloud-wipe 2.7s ease-in-out infinite;opacity:.85}
.travel-rider {position:absolute;z-index:2;left:50%;top:48%;width:min(48vw,520px);height:55%;transform:translate(-50%,-50%);background-image:var(--travel-rider);background-size:contain;background-position:center;background-repeat:no-repeat;filter:drop-shadow(0 12px 12px #27416355);animation:travel-bob 1.1s ease-in-out infinite alternate}
.travel-copy {position:absolute;z-index:3;bottom:7%;padding:1rem 1.5rem;border-radius:22px;background:#fffefaed;border:3px solid #fff;box-shadow:0 8px 20px #3a4d7433;text-align:center;color:#332c67}
.travel-copy h1 {margin:.1rem 0;font-size:clamp(1.5rem,4vw,2.5rem)}.travel-copy p {margin:.1rem;font-size:1.1rem;font-weight:900}
@keyframes cloud-fly {0%,100%{transform:translateX(0) scale(1)}50%{transform:translateX(18vw) scale(1.08)}}
@keyframes cloud-wipe {0%{transform:translateX(-8%) scale(1);opacity:.2}50%{transform:translateX(6%) scale(1.08);opacity:.9}100%{transform:translateX(17%) scale(1.18);opacity:.25}}
@keyframes travel-bob {to{margin-top:-18px;filter:drop-shadow(0 18px 14px #27416344) brightness(1.08)}}
.dragon-battle-title {margin:.2rem 0 .65rem;padding:.7rem 1rem;border-radius:22px;background:linear-gradient(110deg,#39316e,#7557bf 58%,#a183e2);color:white;box-shadow:0 9px 21px #413b7133}
.dragon-battle-title h1 {color:#fff!important;font-size:clamp(1.25rem,2.5vw,1.9rem);margin:.08rem 0}.dragon-battle-title p {color:#f3eeff;font-weight:800;margin:.12rem 0}
.dragon-arena {--scene-bg:none;--hero-art:none;--enemy-art:none;position:relative;isolation:isolate;overflow:hidden;min-height:570px;height:min(72vh,740px);border:6px solid white;border-radius:28px;box-shadow:0 15px 32px #29376844;background-image:linear-gradient(180deg,#10213a12,#1a21411c 63%,#19173344),var(--scene-bg);background-size:cover;background-position:center;}
.dragon-arena.world-0 {--scene-bg:url('/app/static/world_meadow.webp')}.dragon-arena.world-1 {--scene-bg:url('/app/static/world_forest.webp')}.dragon-arena.world-2 {--scene-bg:url('/app/static/world_crystal.webp')}.dragon-arena.world-3 {--scene-bg:url('/app/static/world_storm.webp')}.dragon-arena.world-4 {--scene-bg:url('/app/static/world_obsidian.webp')}
.dragon-arena:before {content:'';position:absolute;z-index:0;inset:0;background:linear-gradient(90deg,#15314a0c,#18214908 54%,#23173a12);pointer-events:none}
.arena-sky-flare {position:absolute;z-index:1;left:42%;top:18%;width:18%;height:23%;border-radius:50%;background:radial-gradient(circle,#fff8b873,transparent 72%);filter:blur(5px);animation:flare-glow 3s ease-in-out infinite alternate}
.arena-cloud-rail {position:absolute;inset:5% 0 auto;height:19%;z-index:1;opacity:.8;background:radial-gradient(ellipse at 12% 62%,#fff 0 8%,transparent 16%),radial-gradient(ellipse at 85% 30%,#fff 0 7%,transparent 15%);filter:drop-shadow(0 5px 8px #33476622);animation:cloud-drift 15s linear infinite alternate}
.arena-world-name {position:absolute;z-index:5;top:2.2%;left:50%;transform:translateX(-50%);max-width:90%;padding:.4rem .85rem;border-radius:999px;border:2px solid #fff;background:#293057a8;color:white;font-weight:1000;font-size:clamp(.8rem,1.3vw,1rem);text-align:center;white-space:nowrap;box-shadow:0 3px 10px #19233b44}
.dragon-rider {position:absolute;z-index:3;bottom:5%;background-repeat:no-repeat;background-position:center bottom;background-size:contain;filter:drop-shadow(0 11px 8px #17223866);transform-origin:center bottom}
.dragon-rider.hero {left:4%;width:34%;height:55%;background-image:var(--hero-art);animation:hero-dragon-flight 4s ease-in-out infinite}
.dragon-rider.enemy {right:2.5%;width:var(--enemy-width);height:var(--enemy-height);background-image:var(--enemy-art);animation:enemy-dragon-flight 3.5s ease-in-out infinite}
.dragon-rider.hero.rider-kate {--hero-art:url('/app/static/dragon_rider_kate.webp')}.dragon-rider.hero.rider-lola {--hero-art:url('/app/static/dragon_rider_lola_pink.webp')}.dragon-rider.enemy {--enemy-art:url('/app/static/dragon_rider_maldred.webp')}
.dragon-rider.hero.hurt {animation:hero-hit .5s ease-in-out 1,hero-dragon-flight 4s ease-in-out infinite}
.dragon-rider.enemy.hurt {animation:enemy-hit .65s ease-in-out 1,enemy-dragon-flight 3.5s ease-in-out infinite;filter:drop-shadow(0 10px 9px #20152b77) saturate(.7)}
.dragon-rider.enemy.defeated {animation:dragon-fade-away 2.5s cubic-bezier(.2,.7,.2,1) forwards}
.dragon-rider.hero.defeated {animation:dragon-fade-away 2.5s cubic-bezier(.2,.7,.2,1) forwards}
.rider-health {position:absolute;left:50%;top:-9%;transform:translateX(-50%);width:min(100%,330px);padding:.34rem .48rem;border-radius:14px;border:2px solid #fff;background:#182347b8;color:white;text-align:center;font-size:clamp(.68rem,1.1vw,.9rem);font-weight:1000;text-shadow:0 2px 4px #10162a;box-shadow:0 4px 10px #17203955;white-space:nowrap}
.rider-health .health-track {height:11px;margin-top:.22rem;border:2px solid #fff;background:#3b244e;border-radius:999px;overflow:hidden;box-shadow:0 2px 5px #15142b77}
.rider-health .health-fill {display:block;height:100%;border-radius:999px;background:linear-gradient(90deg,#63e48c,#f8d64e)}
.enemy .rider-health .health-fill {background:linear-gradient(90deg,#ff687b,#ffce53)}
.arena-hurry {position:absolute;z-index:8;right:2.5%;top:9%;width:min(40%,360px);padding:.65rem .8rem;border:3px solid white;border-radius:18px;background:linear-gradient(135deg,#ffdf59,#ff9c42);color:#3e2b50;font-weight:1000;text-align:center;box-shadow:0 5px 0 #98523f,0 0 25px #fff2a9;animation:warning-pop .4s ease-out,warning-bounce .8s ease-in-out infinite alternate}
.arena-hurry b {display:block;font-size:1.04rem}.arena-hurry span {display:block;font-size:.83rem}
.shadow-bolt {position:absolute;z-index:6;left:76%;top:45%;width:30px;height:30px;border-radius:50%;border:2px solid #fff0ff;background:radial-gradient(circle at 32% 25%,#fff 0 8%,#ffcaff 14%,#e24fff 44%,#8122c6 72%,#451268);box-shadow:0 0 14px #f0a4ff,0 0 35px #d454ff;animation:bolt-swoop 4.4s cubic-bezier(.38,.02,.54,.98) infinite}
.shadow-bolt:after {content:'✨';position:absolute;font-size:1.15rem;left:-8px;top:-10px;filter:drop-shadow(0 0 8px #ffb5ff)}
.gear-projectile {position:absolute;z-index:7;left:29%;top:54%;font-size:clamp(1.7rem,4vw,3rem);filter:drop-shadow(0 0 13px white);animation:gear-shot 1.15s ease-out forwards}
.gear-impact {position:absolute;z-index:8;left:73%;top:50%;font-size:clamp(2rem,5vw,4rem);animation:impact-burst .8s ease-out forwards;filter:drop-shadow(0 0 16px #fff)}
.damage-pop {position:absolute;z-index:8;left:70%;top:43%;color:#fff5a8;font-size:1.7rem;font-weight:1000;text-shadow:0 3px 5px #402252;animation:damage-float 1s ease-out forwards}
.shield-aura {position:absolute;z-index:4;left:1%;bottom:9%;width:38%;height:53%;border-radius:50%;border:6px solid #baf7ff;box-shadow:inset 0 0 30px #a5f8ff,0 0 30px 12px #87f2ff;animation:shield-glow .9s ease-in-out 2}
.battle-stage {position:relative}
.new-gear-burst {position:absolute;z-index:9;left:50%;top:7%;transform:translateX(-50%);width:min(74%,600px);padding:.62rem .8rem;border:4px solid white;border-radius:18px;background:linear-gradient(130deg,#fff269,#ffb53c);color:#3a2e61;text-align:center;box-shadow:0 6px 0 #9b6141,0 0 32px 11px #ffe957aa;animation:new-gear-pop .5s cubic-bezier(.2,1.8,.3,1) 1}
.new-gear-burst b {display:block;font-size:1.15rem}.new-gear-burst span {font-weight:900}
.st-key-battle_stage {position:relative;}
.st-key-battle_stage [class*="st-key-equip_"] {position:absolute!important;z-index:10;width:clamp(98px,16%,150px);min-height:0!important;}
.st-key-battle_stage .st-key-equip_0 {left:30%!important;bottom:16%!important}.st-key-battle_stage .st-key-equip_1 {left:30%!important;bottom:34%!important}.st-key-battle_stage .st-key-equip_2 {left:46%!important;bottom:16%!important}.st-key-battle_stage .st-key-equip_3 {left:46%!important;bottom:34%!important}.st-key-battle_stage .st-key-equip_4 {left:30%!important;bottom:52%!important}.st-key-battle_stage .st-key-equip_5 {left:46%!important;bottom:52%!important}
.st-key-battle_stage [class*="st-key-equip_"] button {min-height:75px!important;border:3px solid white!important;border-radius:18px!important;background:linear-gradient(145deg,#fff886,#ffc13f)!important;color:#332557!important;font-size:clamp(.68rem,.9vw,.82rem)!important;font-weight:1000!important;line-height:1.06!important;white-space:pre-line!important;box-shadow:0 0 0 4px #ffe265aa,0 0 23px 8px #ffe24c99!important;animation:new-spell-glow .9s ease-in-out infinite alternate}
.st-key-battle_stage [class*="st-key-equip_"] button:hover {transform:translateY(-3px) scale(1.04)!important}
.st-key-battle_stage [class*="st-key-equip_"] button p {white-space:pre-line!important}
.battle-win,.battle-game-over {position:absolute;z-index:12;left:50%;top:42%;transform:translate(-50%,-50%);width:min(75%,600px);padding:1rem 1.2rem;border:4px solid white;border-radius:25px;background:linear-gradient(145deg,#fff9c7,#fff);box-shadow:0 12px 35px #231d4777;text-align:center;color:#332c64;animation:winner-pop .55s cubic-bezier(.2,1.6,.35,1)}
.battle-win h2,.battle-game-over h2 {font-size:clamp(1.5rem,3.2vw,2.4rem);margin:.2rem}.battle-win p,.battle-game-over p {margin:.2rem;font-weight:900;font-size:1.03rem}
.battle-game-over {background:linear-gradient(145deg,#ffddeb,#fff);border-color:#fff}
.arena-ground-swoosh {position:absolute;z-index:1;left:-8%;right:-8%;bottom:-9%;height:26%;border-radius:50%;background:linear-gradient(180deg,#fff1 0%,#fff2 35%,#22234c2a 100%);pointer-events:none}
.store-panel {padding:.7rem;border:3px solid white;border-radius:25px;background:linear-gradient(155deg,#fffdf4,#f4efff);box-shadow:0 9px 22px #453c7822}
.store-panel h2 {font-size:1.25rem;margin:.1rem 0 .15rem}.store-panel p {font-size:.83rem;margin:.12rem 0 .5rem;color:#59537b;font-weight:800}
.store-alert {padding:.58rem .62rem;margin:.35rem 0 .6rem;border:2px solid #ffd760;border-radius:17px;background:linear-gradient(135deg,#fff6c9,#fff);color:#44355f;text-align:center;font-size:.88rem;font-weight:1000;box-shadow:0 4px 0 #7a654522}
.store-alert strong {display:block;font-size:1rem}.gear-card-caption {margin:.35rem 0 .15rem;font-weight:1000;color:#554b7f}
.st-key-buy_fire_breath,.st-key-buy_dragon_shield,.st-key-buy_ice_blast,.st-key-buy_skyblade,.st-key-buy_thunder_roar,.st-key-buy_starfire {margin:.3rem 0 .48rem!important}
.st-key-buy_fire_breath button,.st-key-buy_dragon_shield button,.st-key-buy_ice_blast button,.st-key-buy_skyblade button,.st-key-buy_thunder_roar button,.st-key-buy_starfire button {width:100%!important;min-height:90px!important;height:auto!important;display:block!important;padding:.55rem .58rem!important;border:2px solid white!important;border-left:8px solid var(--item-color,#fb9e3d)!important;border-radius:17px!important;background:linear-gradient(145deg,#fff,#fff4d0)!important;color:#332e5b!important;text-align:left!important;white-space:pre-line!important;font-size:.77rem!important;line-height:1.13!important;font-weight:900!important;box-shadow:0 4px 0 #51457129,0 0 0 1px #e8dfd0!important}
.st-key-buy_fire_breath button:hover,.st-key-buy_dragon_shield button:hover,.st-key-buy_ice_blast button:hover,.st-key-buy_skyblade button:hover,.st-key-buy_thunder_roar button:hover,.st-key-buy_starfire button:hover {transform:translateY(-3px) scale(1.015)!important;border-color:#fff!important;box-shadow:0 6px 0 #51457129,0 0 0 4px #ffe064!important}
.st-key-buy_fire_breath button p,.st-key-buy_dragon_shield button p,.st-key-buy_ice_blast button p,.st-key-buy_skyblade button p,.st-key-buy_thunder_roar button p,.st-key-buy_starfire button p {white-space:pre-line!important;line-height:1.14!important;margin:.05rem 0!important}
.challenge-dragon-banner {position:relative;height:clamp(185px,32vh,300px);overflow:hidden;margin:.3rem 0 .6rem;border:4px solid white;border-radius:22px;box-shadow:0 9px 24px #2c2c5a33;background:linear-gradient(180deg,#74c9ee,#e6f8ff 62%,#76c67e 63%);}
.challenge-dragon-sprite {position:absolute;bottom:-3%;width:37%;height:95%;background-size:contain;background-position:center bottom;background-repeat:no-repeat;filter:drop-shadow(0 4px 6px #18233b55)}
.challenge-dragon-sprite.good {left:1%;background-image:var(--hero-art)}.challenge-dragon-sprite.bad {right:1%;background-image:var(--enemy-art)}
.challenge-dragon-banner.player-kate {--hero-art:url('/app/static/dragon_rider_kate.webp');--enemy-art:url('/app/static/dragon_rider_maldred.webp')}.challenge-dragon-banner.player-lola {--hero-art:url('/app/static/dragon_rider_lola_pink.webp');--enemy-art:url('/app/static/dragon_rider_maldred.webp')}
.challenge-dragon-sprite.good.defeated {animation:dragon-fade-away 2.5s cubic-bezier(.2,.7,.2,1) forwards}
.travel-screen.rider-kate {--travel-rider:url('/app/static/dragon_rider_kate.webp')}.travel-screen.rider-lola {--travel-rider:url('/app/static/dragon_rider_lola_pink.webp')}
.challenge-bolt {position:absolute;left:69%;top:35%;font-size:2rem;filter:drop-shadow(0 0 14px #e452ff);animation:bolt-swoop 3.5s linear infinite}
.challenge-hp {position:absolute;z-index:4;left:3%;bottom:2%;width:41%;padding:.3rem .4rem;border-radius:13px;background:#182347bd;color:#fff;text-align:center;font-weight:1000;font-size:.78rem;text-shadow:0 1px 3px #111}
.challenge-hp .health-track {height:10px;border:2px solid #fff;border-radius:999px;overflow:hidden}.challenge-hp .health-fill {display:block;height:100%;background:linear-gradient(90deg,#60dc85,#f5d54d)}
.store-success {padding:.65rem;border:3px solid #ffe14c;border-radius:18px;background:linear-gradient(135deg,#fff9b9,#fff);text-align:center;color:#352855;font-weight:1000;box-shadow:0 0 22px #ffe35d}
@keyframes flare-glow {to{opacity:.45;transform:scale(1.3)}}
@keyframes cloud-drift {to{transform:translateX(5%)}}
@keyframes hero-dragon-flight {0%,100%{transform:translate(0,0) rotate(-1deg)}27%{transform:translate(10px,-16px) rotate(1deg)}55%{transform:translate(30px,-4px) rotate(0)}78%{transform:translate(14px,-20px) rotate(-1deg)}}
@keyframes enemy-dragon-flight {0%,100%{transform:translate(0,0) rotate(1deg)}25%{transform:translate(-13px,-18px) rotate(-1deg)}53%{transform:translate(-32px,-3px) rotate(0)}78%{transform:translate(-12px,-22px) rotate(1deg)}}
@keyframes hero-hit {0%,100%{filter:brightness(1)}40%{filter:brightness(1.8) sepia(.55);transform:translateX(-12px)}}
@keyframes enemy-hit {0%,100%{filter:brightness(1)}35%{filter:brightness(1.8) sepia(.65);transform:translateX(14px) rotate(3deg)}}
@keyframes dragon-fade-away {0%{opacity:1;transform:scale(1) rotate(0);filter:brightness(1)}35%{opacity:1;transform:scale(.8) rotate(7deg);filter:brightness(1.65)}70%{opacity:.55;transform:scale(.36) rotate(-12deg);filter:brightness(2.2)}100%{opacity:0;transform:scale(0) rotate(22deg);filter:brightness(3)}}
@keyframes bolt-swoop {0%,9%{left:77%;top:45%;opacity:0;transform:scale(.6)}14%{opacity:1}75%{left:24%;top:69%;opacity:1;transform:scale(1.25)}100%{left:20%;top:72%;opacity:0;transform:scale(.6)}}
@keyframes gear-shot {0%{left:32%;top:51%;transform:scale(.6);opacity:0}15%{opacity:1}80%{left:72%;top:48%;transform:scale(1.25)}100%{left:78%;top:45%;transform:scale(.3);opacity:0}}
@keyframes impact-burst {0%{opacity:0;transform:scale(.2) rotate(-20deg)}40%{opacity:1;transform:scale(1.4) rotate(10deg)}100%{opacity:0;transform:scale(2.1) rotate(30deg)}}
@keyframes damage-float {to{opacity:0;transform:translateY(-45px) scale(1.3)}}
@keyframes shield-glow {50%{opacity:.3;transform:scale(1.08)}}
@keyframes new-gear-pop {from{opacity:0;transform:translateX(-50%) scale(.55)}to{opacity:1;transform:translateX(-50%) scale(1)}}
@keyframes warning-bounce {to{transform:translateY(5px) rotate(.5deg)}}
@media(max-width:900px) {
 .block-container {padding-left:.55rem!important;padding-right:.55rem!important}
 .drg-map-wrap,.st-key-dragon_world_map {height:min(69vh,680px);min-height:450px}
 .world-marker {width:clamp(90px,16vw,145px)}.world-name {white-space:normal;max-width:145px}
 .st-key-dragon_world_map [class*="st-key-world_hit_"] {width:clamp(84px,17vw,150px);height:clamp(82px,15vw,130px)}
 .dragon-arena {height:min(67vh,670px);min-height:520px}
 .store-panel {padding:.5rem}.store-panel h2 {font-size:1.02rem}.store-panel p {font-size:.74rem}
 .st-key-buy_fire_breath button,.st-key-buy_dragon_shield button,.st-key-buy_ice_blast button,.st-key-buy_skyblade button,.st-key-buy_thunder_roar button,.st-key-buy_starfire button {min-height:85px!important;font-size:.7rem!important;padding:.42rem!important}
 .arena-hurry {width:44%;font-size:.78rem;top:10%}.arena-hurry b{font-size:.88rem}.arena-hurry span{font-size:.72rem}
 .st-key-battle_stage [class*="st-key-equip_"] {width:clamp(92px,17%,132px)}
}
@media(max-width:640px) {
 .drg-intro {align-items:flex-start;padding:.55rem .65rem}.drg-intro p{font-size:.76rem}.drg-chip{font-size:.7rem}
 .drg-map-wrap,.st-key-dragon_world_map {height:64vh;min-height:420px;border-radius:20px}
 .world-marker {width:clamp(75px,19vw,118px)}.world-number {width:42px;height:42px;font-size:1.2rem}.world-name {font-size:.65rem;padding:.19rem .3rem;max-width:110px}
 .world-marker-0 {left:17%;top:64%}.world-marker-1 {left:35%;top:36%}.world-marker-2 {left:53%;top:29%}.world-marker-3 {left:72%;top:49%}.world-marker-4 {left:83%;top:70%}
 .st-key-world_hit_0 {left:17%!important;top:64%!important}.st-key-world_hit_1 {left:35%!important;top:36%!important}.st-key-world_hit_2 {left:53%!important;top:29%!important}.st-key-world_hit_3 {left:72%!important;top:49%!important}.st-key-world_hit_4 {left:83%!important;top:70%!important}
 .st-key-dragon_world_map [class*="st-key-world_hit_"] {width:clamp(68px,20vw,106px);height:clamp(70px,18vw,100px)}
 .dragon-arena {height:560px;min-height:560px;border-radius:20px}
 .rider-health {font-size:.62rem;padding:.25rem;width:120%}.rider-health .health-track{height:8px}
 .dragon-rider.hero {left:1%;width:43%;height:49%;bottom:6%}.dragon-rider.enemy {right:0%;bottom:6%;height:var(--enemy-height);width:var(--enemy-width)}
 .arena-world-name {top:1.8%;font-size:.66rem;padding:.3rem .5rem}
 .arena-hurry {top:9%;right:2%;width:53%;padding:.4rem;font-size:.67rem}.arena-hurry b{font-size:.72rem}.arena-hurry span{font-size:.65rem}
 .shadow-bolt {width:23px;height:23px;animation-name:bolt-swoop-mobile}
 .st-key-battle_stage [class*="st-key-equip_"] {width:90px!important}.st-key-battle_stage .st-key-equip_0,.st-key-battle_stage .st-key-equip_1,.st-key-battle_stage .st-key-equip_4 {left:32%!important}.st-key-battle_stage .st-key-equip_2,.st-key-battle_stage .st-key-equip_3,.st-key-battle_stage .st-key-equip_5 {left:51%!important}
 .st-key-battle_stage [class*="st-key-equip_"] button {min-height:64px!important;font-size:.61rem!important;padding:.22rem!important}
 .battle-win,.battle-game-over {width:90%;top:43%;padding:.7rem}
 .travel-screen {height:70vh;min-height:460px}.travel-rider{width:68vw;height:48%}.travel-copy{bottom:5%;padding:.7rem}
 .st-key-battle_stage {margin-bottom:.5rem}
}
@keyframes bolt-swoop-mobile {0%,9%{left:77%;top:45%;opacity:0;transform:scale(.5)}14%{opacity:1}75%{left:20%;top:66%;opacity:1;transform:scale(1.1)}100%{left:15%;top:70%;opacity:0;transform:scale(.5)}}
"""
TABLET_CSS = r"""
/* Keep touch buttons still while tapping; Safari can retain hover after a tap. */
button {touch-action:manipulation}
.st-key-dragon_world_map {gap:0!important}
.st-key-dragon_world_map [class*="st-key-world_hit_"] .stButton {height:100%!important;width:100%!important}
.st-key-dragon_world_map .drg-map-wrap {box-sizing:border-box;width:100%}
@media (hover:none) and (pointer:coarse) {
 div.stButton > button:hover {transform:none!important}
 .world-marker {pointer-events:none}
}
/* Stack the shop below the arena on narrower iPads and Split View. */
@media (max-width:900px) {
 .st-key-dragon_battle_layout [data-testid="stHorizontalBlock"] {flex-wrap:wrap!important}
 .st-key-dragon_battle_layout [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {width:100%!important;flex:1 1 100%!important;min-width:0!important}
 .drg-intro {flex-wrap:wrap}
}
@media (prefers-reduced-motion:reduce) {
 .world-marker.open .world-number,.world-start-hint,.arena-sky-flare,
 .arena-cloud-rail,.dragon-rider.hero,.dragon-rider.enemy {animation:none!important}
}
"""
COMPACT_CSS = r"""
/* Compact tablet layout: keep the next action inside the visible play area. */
[data-testid="stHeader"] {display:none}
.block-container {padding-top:.45rem!important;padding-bottom:.4rem!important}
[data-testid="stVerticalBlock"] {gap:.45rem}
.drg-intro {padding:.45rem .75rem;margin:0;min-height:0;border-radius:18px}
.drg-intro h1 {font-size:1.35rem}
.drg-select-note {padding:.3rem .65rem;margin:0;font-size:.85rem}
.st-key-dragon_player_bubbles [role="radiogroup"] {gap:.5rem;flex-wrap:nowrap}
.st-key-dragon_player_bubbles label {border:3px solid #dbd1ff;border-radius:999px;padding:.4rem .8rem;background:#fff;min-height:44px;cursor:pointer}
.st-key-dragon_player_bubbles label:has(input:checked) {border-color:#8760d5;background:#f1e6ff;box-shadow:0 0 0 3px #d9c6ff;color:#4b287c}
.st-key-dragon_player_bubbles label > div:first-child {display:none}
.st-key-dragon_player_bubbles label p {font-weight:900;font-size:1rem}
.drg-map-wrap,.st-key-dragon_world_map {height:calc(100vh - 220px)!important;height:calc(100svh - 220px)!important;min-height:260px!important;max-height:820px}
.compact-battle-heading {padding:.25rem .6rem;border-radius:14px;background:#514287;color:#fff;font-weight:900;font-size:1rem}
.st-key-dragon_store [data-testid="stHorizontalBlock"],.st-key-challenge_answers [data-testid="stHorizontalBlock"] {flex-wrap:nowrap!important;gap:.5rem}
.st-key-dragon_store [data-testid="stColumn"],.st-key-challenge_answers [data-testid="stColumn"] {min-width:0!important;flex:1 1 0!important;width:0!important}
.st-key-dragon_store [class*="st-key-buy_"] button {height:76px!important;min-height:76px!important;padding:.2rem!important;border:3px solid #ffd342!important;border-radius:16px!important;background:linear-gradient(145deg,#fffbd7,#ffe28c)!important;animation:action-glow 1.2s ease-in-out infinite alternate;transform:none!important}
.st-key-dragon_store button p {font-size:.9rem!important;font-weight:1000!important;line-height:1.35!important;white-space:pre-line!important}
.st-key-dragon_store button p::first-line {font-size:1.7rem!important}
.st-key-dragon_store button:disabled {animation:none;opacity:.5}
.dragon-arena {height:calc(100vh - 165px)!important;height:calc(100svh - 165px)!important;min-height:260px!important;max-height:920px}
.st-key-battle_stage {margin:0!important}
.st-key-battle_stage .st-key-dragon_victory_continue,.st-key-battle_stage .st-key-dragon_game_over_home {position:absolute!important;z-index:20;left:50%;top:45%;transform:translate(-50%,-50%);width:min(76%,440px)!important}
.st-key-dragon_victory_continue button,.st-key-dragon_game_over_home button {min-height:130px!important;width:100%;background:linear-gradient(145deg,#fff79a,#ffbc39)!important;border:5px solid white!important;border-radius:26px!important;animation:action-glow 1s ease-in-out infinite alternate;color:#342457!important;white-space:pre-line}
.st-key-dragon_victory_continue button p {font-size:1.6rem!important;line-height:1.5;font-weight:1000}
.challenge-dragon-banner {height:clamp(105px,23svh,200px)!important;margin:0!important}
.question-box {padding:.4rem!important;margin:0!important}
.challenge-math {font-size:clamp(2rem,5svh,3rem)!important;line-height:1.15}
.st-key-challenge_answers button {height:64px!important;min-height:56px!important;font-size:1.7rem!important;border:3px solid #b998eb!important;background:#fff6cf!important;animation:answer-glow 1.2s ease-in-out infinite alternate}
.st-key-challenge_answers button p {font-size:1.65rem!important;font-weight:1000}
.st-key-leave_challenge button {min-height:40px!important}
.st-key-battle_stage [class*="st-key-equip_"] button {animation:action-glow 1s ease-in-out infinite alternate}
@keyframes action-glow {from{box-shadow:0 3px 0 #ab7e2e,0 0 0 2px #ffe05488}to{box-shadow:0 4px 0 #ab7e2e,0 0 0 5px #ffdf55aa,0 0 20px 5px #ffe878aa;border-color:#fff!important}}
@keyframes answer-glow {to{box-shadow:0 0 0 3px #c3a3eb77,0 0 12px #c9acec88}}
@media(max-height:740px) {
 .drg-map-wrap,.st-key-dragon_world_map {height:calc(100svh - 190px)!important}
 .challenge-dragon-banner {height:110px!important}
 .st-key-dragon_store [class*="st-key-buy_"] button {height:65px!important;min-height:65px!important}
 .dragon-arena {height:calc(100svh - 150px)!important}
}
@media(prefers-reduced-motion:reduce) {button {animation:none!important;box-shadow:0 0 0 4px #ffd655!important}}
"""
GEAR_CSS = r"""
/* A breathing ring makes every available gear card an obvious touch target. */
.st-key-dragon_store [class*="st-key-buy_"] button {border:4px solid #ffc52d!important;animation:gear-beacon .85s ease-in-out infinite alternate!important}
.st-key-dragon_store button p {font-size:.78rem!important;line-height:1.4!important;text-align:center}
.st-key-dragon_store button p::first-line {font-size:.98rem!important;font-weight:1000}
@keyframes gear-beacon {from{box-shadow:0 3px 0 #b37c23,0 0 0 1px #ffcf3888;filter:brightness(1)}to{box-shadow:0 4px 0 #b37c23,0 0 0 4px #ffd94c,0 0 20px 5px #ffdd51aa;filter:brightness(1.08)}}
.st-key-ready_gear_tray {position:absolute!important;z-index:10;left:50%;top:14%;transform:translateX(-50%);width:min(80%,580px)!important;display:flex;flex-direction:row!important;justify-content:center;gap:.7rem;flex-wrap:wrap}
.st-key-battle_stage .st-key-ready_gear_tray [class*="st-key-equip_"] {position:relative!important;left:auto!important;right:auto!important;top:auto!important;bottom:auto!important;flex:0 1 150px;width:150px!important}
.st-key-ready_gear_tray button {min-height:78px!important;animation:gear-beacon .7s ease-in-out infinite alternate!important;border:4px solid white!important}
.st-key-ready_gear_tray button p {font-size:.9rem!important;font-weight:1000!important;line-height:1.35!important}
.dragon-rider.enemy {height:auto!important;width:var(--enemy-width)!important;background-image:none!important;animation:none;bottom:5%;right:2.5%}
.enemy-body {position:relative;width:100%}
.enemy-image {width:100%;aspect-ratio:3 / 2;background:var(--current-enemy) center / contain no-repeat}
.dragon-rider.enemy .rider-health {top:-44px;max-width:100%}
.enemy-body .shadow-bolt,.challenge-dragon-sprite.bad .shadow-bolt {left:var(--mouth-x,8%);top:var(--mouth-y,48%);width:22px;height:22px;transform:translate(-50%,-50%);animation:mouth-bolt 4.4s linear infinite;pointer-events:none}
@keyframes mouth-bolt {0%,9%{left:var(--mouth-x,8%);top:var(--mouth-y,48%);opacity:0}10%{left:var(--mouth-x,8%);top:var(--mouth-y,48%);opacity:1}78.4%{left:var(--bolt-end-x,-115%);top:75%;opacity:1}83%,100%{left:var(--bolt-end-x,-115%);top:75%;opacity:0}}
.challenge-dragon-sprite.bad {background:none!important;height:auto!important;bottom:3%;--bolt-end-x:-120%}
.challenge-dragon-sprite.bad .enemy-image {aspect-ratio:3 / 2}
@media(prefers-reduced-motion:reduce) {.st-key-dragon_store button,.st-key-ready_gear_tray button {animation:none!important;box-shadow:0 0 0 4px #ffd655!important}}
"""
HEALTH_CSS = r"""
/* Ensure the starting-level label stays legible under every browser theme. */
.st-key-dragon_level_picker label,
.st-key-dragon_level_picker [data-testid="stWidgetLabel"],
.st-key-dragon_level_picker [data-testid="stWidgetLabel"] * {color:#302853!important;-webkit-text-fill-color:#302853!important}
/* Stronger focus for the earned, actionable gear control. */
.st-key-dragon_store .st-key-buy_dragon_shield button p,.st-key-dragon_store .st-key-buy_dragon_shield button p::first-line {font-size:.84rem!important}
.st-key-battle_stage .st-key-ready_gear_tray [class*="st-key-equip_"] {flex:0 1 200px!important;width:200px!important;isolation:isolate}
.st-key-ready_gear_tray button {min-height:110px!important;border:5px solid white!important;background:linear-gradient(145deg,#fff99d,#ffd12f)!important;animation:ready-beacon .8s ease-in-out infinite alternate!important}
.st-key-ready_gear_tray button p {font-size:1.08rem!important;line-height:1.45!important;font-weight:1000!important}
.st-key-ready_gear_tray [class*="st-key-equip_"]::before {content:'';position:absolute;inset:-14px;border:4px solid #ffce31;border-radius:30px;pointer-events:none;animation:ready-ring 1.2s ease-out infinite;z-index:-1}
@keyframes ready-beacon {from{box-shadow:0 6px 0 #b57412,0 0 0 5px #ffdf56,0 0 28px 12px #ffcc29aa;filter:brightness(1)}to{box-shadow:0 6px 0 #b57412,0 0 0 9px #fff081,0 0 50px 22px #ffe962cc;filter:brightness(1.15)}}
@keyframes ready-ring {from{opacity:1;transform:scale(.97)}to{opacity:0;transform:scale(1.18)}}
.heal-pop {position:absolute;z-index:9;left:18%;bottom:45%;color:#bcffcb;font-size:2rem;font-weight:1000;text-shadow:0 2px 5px #145435;animation:damage-float 1.5s ease-out forwards;pointer-events:none}
@media(prefers-reduced-motion:reduce) {.st-key-ready_gear_tray button,.st-key-ready_gear_tray [class*="st-key-equip_"]::before {animation:none!important;box-shadow:0 0 0 7px #ffda38,0 0 25px #ffda38!important}}
"""
FIT_CSS = r"""
/* Leave room for browser chrome and navigation; do not consume the full screen. */
.st-key-navigation_reset {display:none!important}
:root {--play-height:clamp(240px,calc(100svh - 240px),700px)}
[data-testid="stElementContainer"]:has(iframe[height="0"]) {height:0!important;min-height:0!important;margin:0!important;padding:0!important}
.dragon-arena {height:var(--play-height)!important;min-height:240px!important;max-height:700px!important;container-type:inline-size}
.drg-map-wrap,.st-key-dragon_world_map {height:clamp(240px,calc(100svh - 240px),690px)!important;min-height:240px!important;max-height:690px!important}
.travel-screen {height:clamp(240px,calc(100svh - 160px),660px)!important;min-height:240px!important}
.challenge-dragon-banner {height:clamp(80px,17svh,150px)!important}
.st-key-dragon_store [class*="st-key-buy_"] button {height:62px!important;min-height:62px!important}
.st-key-dragon_store button p {line-height:1.25!important}
.st-key-ready_gear_tray {top:17%}
.st-key-ready_gear_tray button {min-height:88px!important}
.dragon-rider.enemy {width:min(var(--enemy-width),calc(var(--play-height) * var(--enemy-factor)))!important}
.dragon-rider.enemy .rider-health {top:0!important;z-index:4}
.enemy-body .shadow-bolt {--bolt-end-x:calc(100% - 75.5cqw)}
.st-key-compact_math_pickers [data-testid="stHorizontalBlock"] {flex-wrap:nowrap!important;gap:.4rem}
.st-key-compact_math_pickers [data-testid="stColumn"] {min-width:0!important}
.st-key-compact_math_pickers [role="radiogroup"] {gap:.3rem!important;flex-wrap:nowrap!important}
.st-key-compact_math_pickers label {border:2px solid #d0bce9;border-radius:999px;background:white;min-height:42px;padding:.25rem .55rem!important;margin:0!important;color:#302853!important;cursor:pointer}
.st-key-compact_math_pickers label p {font-weight:900!important;font-size:.88rem!important;color:#302853!important;white-space:nowrap}
.st-key-compact_math_pickers label > div:first-child {display:none}
.st-key-compact_math_pickers label:has(input:checked) {background:#ffec8a;border-color:#7855b4;box-shadow:0 0 0 2px #d6c2f0}
@media(max-width:700px) {
 .st-key-compact_math_pickers label {padding:.2rem .3rem!important}
 .st-key-compact_math_pickers label p {font-size:.74rem!important}
 .st-key-ready_gear_tray {width:85%!important}
}
"""
CSS = CSS.replace("</style>", DRAGON_CSS + TABLET_CSS + COMPACT_CSS + GEAR_CSS + HEALTH_CSS + FIT_CSS + "</style>")


def init_state() -> None:
    defaults = {
        "screen": "map", "player": "Kate", "math_level": DEFAULT_MATH_LEVEL,
        "unlocked_world": 0, "completed_worlds": [], "active_world": 0,
        "enemy_hp": 0, "hero_hp": 100, "gear_inventory": [], "challenge_item": None,
        "challenge_questions": [], "challenge_index": 0, "challenge_attempt": 0,
        "challenge_started_at": 0.0, "challenge_elapsed": 0,
        "enemy_attack_start_at": 0.0, "enemy_attack_hits": 0, "shield_blocks": 0,
        "travel_started_at": 0.0,
        "defeat_started_at": 0.0, "hero_defeat_started_at": 0.0,
        "challenge_feedback": "", "challenge_notice": "", "map_notice": "",
        "new_gear_highlight": None, "last_item": None, "last_damage": 0,
        "adventure_over": False,
        "adventure_started_at": 0.0, "adventure_finished_at": 0.0,
        "run_math_level": 0, "run_player": "", "run_duration_seconds": 0,
        "run_score": 0, "leaderboard_recorded": False,
        "leaderboard_entries": [], "latest_run": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value.copy() if isinstance(value, list) else value


init_state()
S = st.session_state


@st.cache_data(show_spinner=False, max_entries=16)
def inline_art(filename: str) -> str:
    image_path = Path(__file__).resolve().parent / "static" / filename
    encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
    mime = "image/png" if image_path.suffix == ".png" else "image/webp"
    return f"data:{mime};base64,{encoded}"


# Embed only artwork used on the current screen. This avoids sending the full
# art library with every interaction and does not depend on static URL routing.
player_art = "dragon_rider_lola_pink.webp" if S.get("player") == "Lola" else "dragon_rider_kate.webp"
screen = S.get("screen", "map")
world_index = max(0, min(len(WORLDS) - 1, int(S.get("active_world", 0))))
enemy_art = ["enemy_meadow.webp", "enemy_forest.webp", "enemy_crystal.webp", "enemy_storm.webp", "dragon_rider_maldred.webp"][world_index]
if screen == "map":
    screen_art = ("dragon_world_globe.webp",)
elif screen == "travel":
    screen_art = (player_art,)
elif screen == "battle":
    screen_art = (WORLDS[world_index]["background"], player_art, enemy_art)
elif screen == "spell_challenge":
    screen_art = (player_art, enemy_art)
else:
    screen_art = ()

# Define each image once, even when several scene selectors use the same art.
# Repeating data URLs made every full rerun unnecessarily large on tablets.
art_variables = []
for art_file in ("dragon_world_globe.webp", "dragon_rider_kate.webp",
                 "dragon_rider_lola_pink.webp", "dragon_rider_maldred.webp",
                 "enemy_meadow.webp", "enemy_forest.webp", "enemy_crystal.webp", "enemy_storm.webp",
                 *(world["background"] for world in WORLDS)):
    variable = "--art-" + art_file.rsplit(".", 1)[0].replace("_", "-")
    CSS = CSS.replace(f"url('/app/static/{art_file}')", f"var({variable}, none)")
    if art_file in screen_art:
        art_variables.append(f"{variable}:url('{inline_art(art_file)}')")
art_variables.append("--current-enemy:var(--art-" + enemy_art.rsplit(".", 1)[0].replace("_", "-") + ")")
CSS = CSS.replace("</style>", ":root{" + ";".join(art_variables) + "}</style>")

st.markdown(CSS, unsafe_allow_html=True)


def make_choices(answer: int, max_answer: int) -> list[int]:
    choices = {answer}
    distance = 1
    while len(choices) < 3:
        for item in (answer - distance, answer + distance):
            if 0 <= item <= max_answer:
                choices.add(item)
            if len(choices) == 3:
                break
        distance += 1
    result = list(choices)
    random.shuffle(result)
    return result


def make_problem(level: int) -> dict:
    cfg = MATH_LEVELS[level]
    maximum = cfg["max"]
    subtract = cfg["kind"] == "subtract" or (cfg["kind"] == "mixed" and random.random() < .45)
    if subtract:
        first = random.randint(0, maximum)
        second = random.randint(0, maximum)
        if second > first:
            first, second = second, first
        answer, op = first - second, "−"
        answer_max = maximum
    else:
        first = random.randint(0, maximum)
        second = random.randint(0, maximum)
        answer, op = first + second, "+"
        answer_max = maximum * 2
    expression = f"{first} {op} {second}"
    hint = f"Start at {first} and count {'back' if subtract else 'forward'} {second} {('step' if second == 1 else 'steps')}"
    explanation = f"{expression} = {answer}. {hint} to reach {answer}."
    return {"expression": expression, "answer": answer, "choices": make_choices(answer, answer_max), "hint": hint + ".", "explanation": explanation}


def math_level_note(level: int) -> str:
    return MATH_LEVELS[level]["summary"]


def start_adventure(player: str, level: int) -> None:
    S.update({
        "screen": "map", "player": player, "math_level": level,
        "unlocked_world": 0, "completed_worlds": [], "active_world": 0,
        "enemy_hp": 0, "hero_hp": 100, "gear_inventory": [], "challenge_item": None,
        "challenge_questions": [], "challenge_index": 0, "challenge_attempt": 0,
        "challenge_started_at": 0.0, "challenge_elapsed": 0,
        "enemy_attack_start_at": 0.0, "enemy_attack_hits": 0, "shield_blocks": 0,
        "travel_started_at": 0.0,
        "defeat_started_at": 0.0, "hero_defeat_started_at": 0.0,
        "challenge_feedback": "", "challenge_notice": "", "map_notice": "",
        "new_gear_highlight": None, "last_item": None, "last_damage": 0,
        "adventure_over": False,
        "adventure_started_at": 0.0, "adventure_finished_at": 0.0,
        "run_math_level": int(level), "run_player": player,
        "run_duration_seconds": 0, "run_score": 0, "leaderboard_recorded": False,
    })


def enter_world(index: int) -> None:
    now = time.time()
    if not S.get("adventure_started_at"):
        S["adventure_started_at"] = now
        S["run_math_level"] = int(S["math_level"])
        S["run_player"] = S["player"]
    S["active_world"] = index
    S["enemy_hp"] = WORLDS[index]["hp"]
    # Start the attack countdown after the cloud-flight landing sequence.
    S["enemy_attack_start_at"] = 0.0
    S["enemy_attack_hits"] = 0
    S["defeat_started_at"] = 0.0
    S["hero_defeat_started_at"] = 0.0
    S["last_item"] = None
    S["last_damage"] = 0
    S["new_gear_highlight"] = None
    S["challenge_notice"] = ""
    S["travel_started_at"] = now
    S["screen"] = "travel"


def format_duration(seconds: int) -> str:
    minutes, remainder = divmod(max(0, int(seconds)), 60)
    return f"{minutes}m {remainder:02d}s"


def record_completed_adventure() -> None:
    if S.get("leaderboard_recorded"):
        return
    finished_at = time.time()
    started_at = S.get("adventure_started_at") or finished_at
    duration = max(0, int(finished_at - started_at))
    level = int(S.get("run_math_level") or S["math_level"])
    health = max(0, min(100, int(S["hero_hp"])))
    # Difficulty rewards tackling harder math; remaining hearts and a quick clear
    # add bonuses. The speed bonus is one point per second under 30 minutes.
    score = MATH_LEVELS[level].get("score_weight", level) * 1000 + health * 50 + max(0, 1800 - duration)
    entry = {
        "player": S.get("run_player") or S["player"],
        "level": level,
        "difficulty": MATH_LEVELS[level]["label"] if level >= 101 else f"Level {level} · {MATH_LEVELS[level]['label']}",
        "ending_health": health,
        "duration_seconds": duration,
        "time": format_duration(duration),
        "score": score,
        "finished_at": finished_at,
    }
    entries = list(S.get("leaderboard_entries", []))
    entries.append(entry)
    S["leaderboard_entries"] = sorted(entries, key=lambda row: (row["score"], row["ending_health"], -row["duration_seconds"]), reverse=True)[:25]
    S["adventure_finished_at"] = finished_at
    S["run_duration_seconds"] = duration
    S["run_score"] = score
    S["leaderboard_recorded"] = True
    S["latest_run"] = entry


def update_enemy_attacks() -> None:
    if S["screen"] not in ("battle", "spell_challenge"):
        return
    if S["hero_hp"] <= 0:
        S["hero_defeat_started_at"] = S.get("hero_defeat_started_at") or time.time()
        return
    if S["enemy_hp"] <= 0 or S.get("defeat_started_at") or S.get("hero_defeat_started_at"):
        return
    elapsed = time.time() - S.get("enemy_attack_start_at", 0.0) - ATTACK_HIT_OFFSET_SECONDS
    if elapsed < 0:
        return
    hit_count = 1 + int(elapsed // ATTACK_INTERVAL_SECONDS)
    missed_hits = hit_count - S.get("enemy_attack_hits", 0)
    if missed_hits > 0:
        blocked_hits = min(missed_hits, int(S.get("shield_blocks", 0)))
        if blocked_hits:
            S["shield_blocks"] -= blocked_hits
            S["shield_flash_until"] = time.time() + 1.0
        missed_hits -= blocked_hits
        previous_hp = S["hero_hp"]
        S["hero_hp"] = max(0, previous_hp - missed_hits)
        S["enemy_attack_hits"] = hit_count
        if previous_hp > 0 and S["hero_hp"] == 0:
            S["hero_defeat_started_at"] = time.time()


def begin_item_challenge(item_id: str) -> None:
    spell = GEAR[item_id]
    S["challenge_item"] = item_id
    S["challenge_questions"] = [make_problem(S["math_level"]) for _ in range(spell["questions"])]
    S["challenge_index"] = 0
    S["challenge_attempt"] = 0
    S["challenge_started_at"] = time.time()
    S["challenge_elapsed"] = 0
    S["challenge_feedback"] = ""
    S["last_item"] = None
    S["last_damage"] = 0
    S["screen"] = "spell_challenge"


def answer_challenge(answer: int) -> None:
    problem = S["challenge_questions"][S["challenge_index"]]
    if answer == problem["answer"]:
        S["challenge_index"] += 1
        S["challenge_attempt"] = 0
        S["challenge_feedback"] = "Yes! One more answer powers your spell!"
        if S["challenge_index"] >= len(S["challenge_questions"]):
            spell_id = S["challenge_item"]
            S["gear_inventory"].append(spell_id)
            S["new_gear_highlight"] = spell_id
            S["challenge_notice"] = f"{GEAR[spell_id]['emoji']} {GEAR[spell_id]['name']} is ready! Tap the glowing spell beside your wizard to cast it."
            S["screen"] = "battle"
    else:
        S["challenge_attempt"] += 1
        S["challenge_feedback"] = "Not that one yet. Try again, or tap for a counting hint!"


def use_gear(inventory_index: int) -> None:
    if inventory_index >= len(S["gear_inventory"]):
        return
    spell_id = S["gear_inventory"].pop(inventory_index)
    spell = GEAR[spell_id]
    S["new_gear_highlight"] = None
    S["challenge_notice"] = ""
    S["last_item"] = spell_id
    if spell["kind"] == "heal":
        previous_health = int(S["hero_hp"])
        S["hero_hp"] = min(100, previous_health + spell["heal"])
        S["last_heal"] = S["hero_hp"] - previous_health
        S["heal_flash_until"] = time.time() + 1.5
        S["last_damage"] = 0
        S["challenge_notice"] = f"❤️ +{S['last_heal']} hearts!"
        S["screen"] = "battle"
        return
    S["last_damage"] = min(spell["damage"], S["enemy_hp"])
    S["enemy_hp"] = max(0, S["enemy_hp"] - spell["damage"])
    if S["enemy_hp"] == 0:
        index = S["active_world"]
        if index not in S["completed_worlds"]:
            S["completed_worlds"].append(index)
        if index < len(WORLDS) - 1:
            S["unlocked_world"] = index + 1
            S["map_notice"] = f"🏆 {WORLDS[index]['boss']} and {WORLDS[index]['dragon']} are defeated! World {index + 2} is ready on the globe! Your dragon keeps its hearts."
        else:
            S["adventure_over"] = True
            S["map_notice"] = "🌟 Maldred and Nightfang are defeated! The Starwilds are sparkling again!"
            S["adventure_finished_at"] = time.time()
            record_completed_adventure()
        S["defeat_started_at"] = time.time()
        S["screen"] = "battle"
    else:
        S["screen"] = "battle"


def hero_svg(color: str = "#8a71d5") -> str:
    return f"""<svg class='sprite' viewBox='0 0 180 220' aria-hidden='true'>
    <ellipse cx='91' cy='207' rx='56' ry='10' fill='rgba(35,35,69,.2)'/>
    <path d='M48 202 Q53 139 68 122 L111 122 Q131 147 139 202 Q97 217 48 202Z' fill='{color}' stroke='#41376f' stroke-width='5'/>
    <path d='M69 127 L90 160 L112 126' fill='#fff2cf' stroke='#41376f' stroke-width='4'/>
    <circle cx='91' cy='89' r='37' fill='#f4c99f' stroke='#4f3c62' stroke-width='4'/>
    <path d='M55 85 Q55 35 95 32 Q134 37 128 85 Q107 62 80 66 Q68 67 55 85Z' fill='#523d71'/>
    <path d='M38 62 L94 4 L140 64 Q91 48 38 62Z' fill='{color}' stroke='#41376f' stroke-width='5'/>
    <path d='M32 66 Q89 49 148 68 Q116 84 34 76Z' fill='#44376d' stroke='#41376f' stroke-width='4'/>
    <circle cx='77' cy='91' r='4' fill='#302853'/><circle cx='105' cy='91' r='4' fill='#302853'/>
    <path d='M81 107 Q92 116 103 106' fill='none' stroke='#a34e56' stroke-width='4' stroke-linecap='round'/>
    <path d='M52 139 Q31 148 25 171' fill='none' stroke='#f4c99f' stroke-width='12' stroke-linecap='round'/>
    <path d='M130 142 Q145 153 151 168' fill='none' stroke='#f4c99f' stroke-width='12' stroke-linecap='round'/>
    <path d='M23 173 L25 133' stroke='#745a37' stroke-width='6' stroke-linecap='round'/><path d='M13 135 L25 115 L37 135Z' fill='#ffe66c'/>
    <circle cx='25' cy='111' r='12' fill='#fff9c7' opacity='.85'/></svg>"""


def boss_svg(index: int, hurt: bool = False) -> str:
    colors = ["#58704e", "#596b4b", "#68508f", "#526b96", "#493b70"]
    trim = ["#d78857", "#72ae62", "#76dcf0", "#68b9ec", "#c95c87"]
    color, accent = colors[index], trim[index]
    mouth = "M75 111 Q91 101 106 111" if hurt else "M76 106 Q91 112 106 106"
    return f"""<svg class='sprite' viewBox='0 0 180 220' aria-hidden='true'>
    <ellipse cx='91' cy='207' rx='58' ry='10' fill='rgba(35,35,69,.24)'/>
    <path d='M42 203 Q50 136 65 123 L117 123 Q134 151 141 203 Q95 216 42 203Z' fill='{color}' stroke='#302843' stroke-width='5'/>
    <path d='M60 142 L89 164 L119 141' fill='none' stroke='{accent}' stroke-width='8'/>
    <circle cx='91' cy='89' r='39' fill='#9cb278' stroke='#352e43' stroke-width='5'/>
    <path d='M52 78 Q54 29 92 27 Q129 32 132 77 L113 68 L100 78 L84 66 L68 80Z' fill='{color}' stroke='#302843' stroke-width='5'/>
    <path d='M48 68 Q88 47 135 69 L126 82 Q90 69 54 83Z' fill='{accent}' stroke='#302843' stroke-width='4'/>
    <path d='M74 89 L83 91 M101 91 L110 89' stroke='#2e2545' stroke-width='5' stroke-linecap='round'/>
    <path d='{mouth}' fill='none' stroke='#5c303a' stroke-width='4' stroke-linecap='round'/>
    <path d='M54 139 Q37 151 31 174 M126 140 Q145 149 151 173' fill='none' stroke='#9cb278' stroke-width='13' stroke-linecap='round'/>
    <path d='M28 175 L22 153 L42 158Z M153 174 L142 158 L164 154Z' fill='{accent}' stroke='#302843' stroke-width='3'/>
    <path d='M59 48 L69 31 L77 51 M105 49 L113 28 L123 49' fill='none' stroke='#f5df9d' stroke-width='5' stroke-linecap='round'/>
    {"<path d='M57 85 L65 102 M126 83 L118 100' stroke='#ffe3c2' stroke-width='5' opacity='.9'/>" if hurt else ""}</svg>"""


def world_marker(num: int, status: str, title: str) -> str:
    hint = ""
    if status == "open":
        hint_text = "👇 TAP WORLD 1!" if num == 1 else "👇 TAP TO FLY!"
        hint = f"<div class='world-start-hint'>{hint_text}</div>"
    return f"""<div class='world-marker world-marker-{num - 1} {status}'>
      {hint}<div class='world-number'>{num}</div><div class='world-name'>{title}</div></div>"""


def globe_map() -> str:
    markers = []
    for index, world in enumerate(WORLDS):
        if index in S["completed_worlds"]:
            status = "done"
        elif index == S["unlocked_world"]:
            status = "open"
        else:
            status = "locked"
        markers.append(world_marker(index + 1, status, world["place"]))
    return "<div class='dragon-globe-art' aria-label='Magical globe with five dragon worlds'>" + "".join(markers) + "</div>"


def render_hero(title: str, subtitle: str, eyebrow: str = "The Starwilds") -> None:
    st.markdown(f"<div class='hero'><div class='eyebrow'>{eyebrow}</div><h1>{title}</h1><p>{subtitle}</p></div>", unsafe_allow_html=True)


def render_home() -> None:
    render_hero("The Starwilds Wizard Quest", "Choose your wizard and math level. Then help save a magical island from Maldred!")
    left, right = st.columns([.9, 1.1], gap="large")
    with left:
        st.markdown("### Who is playing?")
        player = st.session_state.get("home_player", "Kate")
        pick_kate, pick_lola = st.columns(2, gap="small")
        with pick_kate:
            if st.button("🌸  Kate", key="home_kate", type="primary" if player == "Kate" else "secondary", use_container_width=True):
                st.session_state.home_player = "Kate"
                st.rerun()
        with pick_lola:
            if st.button("💙  Lola", key="home_lola", type="primary" if player == "Lola" else "secondary", use_container_width=True):
                st.session_state.home_player = "Lola"
                st.rerun()
        wizard_color = "#f0a7c5" if player == "Kate" else "#74cfe0"
        st.markdown(f"<div class='home-card' style='border-top:6px solid {wizard_color}'><div style='font-size:3.5rem'>🧙🏻‍♀️</div><b style='font-size:1.2rem'>Wizard {player}</b><p>A brave spell-caster, ready to protect the Starwilds!</p></div>", unsafe_allow_html=True)
    with right:
        st.markdown("### Pick a starting math level")
        level = st.select_slider("Math level", options=list(MATH_LEVELS), value=1, format_func=lambda n: str(n), key="home_level")
        cfg = MATH_LEVELS[int(level)]
        st.markdown(f"<div class='home-card' style='border-top:6px solid #f0bd48'><div style='font-size:2.5rem'>📚 ✨</div><b style='font-size:1.2rem'>Level {level}: {cfg['label']}</b><p>{math_level_note(int(level))}</p></div>", unsafe_allow_html=True)
        st.caption("You can change the practice level from the island map at any time.")
    st.markdown("### How to save the island")
    st.info("Click a castle to meet its bad wizard. Pick one of four spells, solve its math challenge, then click your glowing spell card to cast it. Stronger castles have more health!")
    if st.button("🏝️ Enter the Starwilds", type="primary", use_container_width=True, key="start_game"):
        start_adventure(player, int(level))
        st.rerun()


def render_map() -> None:
    locked = bool(S.get("adventure_started_at"))
    if "map_player_picker" in st.session_state:
        S["player"] = st.session_state["map_player_picker"]
    if "map_level" in st.session_state:
        S["math_level"] = int(st.session_state["map_level"])
    subtitle = "Choose your wizard and level, then tap the glowing World 1 to begin!" if not locked else f"Tap glowing World {S['unlocked_world'] + 1} to fly into your next adventure!"
    st.markdown(f"<div class='map-topbar'><div><h1>🐉 Wizard {S['player']}'s Dragon Worlds</h1><p>{subtitle}</p></div><div class='map-level'>{WORLDS[S['unlocked_world']]['emoji']} World {S['unlocked_world'] + 1} is ready</div></div>", unsafe_allow_html=True)
    player_col, level_col, progress_col = st.columns([1.05, 2, 1.05], vertical_alignment="center", gap="small")
    with player_col:
        selected_player = st.selectbox(
            "Choose your wizard",
            ["Kate", "Lola"],
            index=0 if S["player"] == "Kate" else 1,
            key="map_player_picker",
            disabled=locked,
        )
        S["player"] = selected_player
    with level_col:
        updated_level = st.select_slider(
            "Choose your math level",
            options=list(MATH_LEVELS),
            value=S["math_level"],
            key="map_level",
            format_func=str,
            disabled=locked,
        )
        S["math_level"] = int(updated_level)
        st.caption(f"Level {updated_level} · {math_level_note(int(updated_level))}")
    with progress_col:
        st.markdown(f"<span class='pill'>🌍 {len(S['completed_worlds'])} / 5 worlds saved</span>", unsafe_allow_html=True)
    if locked:
        st.caption(f"Dragon Master {S['run_player']} · Math Level {S['run_math_level']} · Dragon hearts carry between worlds")
    with st.container(key="dragon_world_map"):
        st.markdown(globe_map(), unsafe_allow_html=True)
        for index, world in enumerate(WORLDS):
            available = index == S["unlocked_world"] and index not in S["completed_worlds"]
            if st.button(f"World {index + 1}: {world['place']}", key=f"world_hit_{index}", disabled=not available, help=f"World {index + 1}: {world['place']} — {world['boss']} and {world['dragon']}"):
                enter_world(index)
                st.rerun()
    if S.get("map_notice"):
        st.markdown(f"<div class='notice'>{S['map_notice']}</div>", unsafe_allow_html=True)
    if S["adventure_over"]:
        st.markdown("<div class='challenge-finish'><div style='font-size:3rem'>🐉 ✨ 🌍 ✨ 🐉</div><h2>Maldred is defeated!</h2><p>The Starwilds sparkle again thanks to your dragon magic.</p></div>", unsafe_allow_html=True)
        if st.button("📊 View the leaderboard", key="map_leaderboard", use_container_width=True):
            S["screen"] = "leaderboard"
            st.rerun()


def render_leaderboard() -> None:
    st.markdown(
        "<div class='leaderboard-hero'><div class='eyebrow'>THE STARWILDS · HALL OF HEROES</div><h1>🏆 Wizard Leaderboard</h1><p>Brave math, healthy hearts, and speedy spell-casting earn the most stars!</p></div>",
        unsafe_allow_html=True,
    )
    latest = S.get("latest_run")
    if latest:
        summary_cols = st.columns(4, gap="small")
        summary_values = [
            (f"🧙 {latest['player']}", "Wizard"),
            (latest["difficulty"], "Math difficulty"),
            (f"💚 {latest['ending_health']} / 100", "Hearts at the finish"),
            (latest["time"], "Adventure time"),
        ]
        for col, (value, label) in zip(summary_cols, summary_values):
            with col:
                st.markdown(f"<div class='leaderboard-summary'><span class='summary-value'>{value}</span><span class='summary-label'>{label}</span></div>", unsafe_allow_html=True)
        st.success(f"🌟 {latest['player']} finished with **{latest['score']:,} points**!")
    else:
        st.info("Finish all five castles to add your first score to the Hall of Heroes.")

    st.markdown("<div class='leaderboard-table-title'>✨ Top Starwilds Champions</div>", unsafe_allow_html=True)
    entries = S.get("leaderboard_entries", [])
    if entries:
        rows = [
            {
                "Rank": rank,
                "Name": entry["player"],
                "Difficulty": entry["difficulty"],
                "Ending health": f"{entry['ending_health']} / 100",
                "Time": entry["time"],
                "Score": entry["score"],
            }
            for rank, entry in enumerate(entries[:10], start=1)
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True, height=min(430, 48 + 36 * len(rows)))
    else:
        st.markdown("<div class='notice'>Your first completed adventure will appear here!</div>", unsafe_allow_html=True)
    st.caption("Score = math difficulty × 1,000 + ending hearts × 50 + speed bonus (1 point for each second under 30 minutes).")
    if st.button("🔁 Start a new adventure", key="new_adventure", use_container_width=True):
        start_adventure(S["player"], int(S["math_level"]))
        st.rerun()


@st.fragment(run_every="1s")
def render_battle_scene() -> None:
    if S["screen"] != "battle":
        return
    update_enemy_attacks()
    index = S["active_world"]
    castle = WORLDS[index]
    now = time.time()
    defeated = S["enemy_hp"] <= 0 and bool(S.get("defeat_started_at"))
    defeat_elapsed = now - S["defeat_started_at"] if defeated else 0
    hero_defeated = S["hero_hp"] <= 0 and bool(S.get("hero_defeat_started_at"))
    hero_defeat_elapsed = now - S["hero_defeat_started_at"] if hero_defeated else 0
    enemy_ratio = max(0, S["enemy_hp"]) / castle["hp"]
    hurt = S["enemy_hp"] < castle["hp"]
    effect = GEAR.get(S.get("last_item") or "")
    effect_html = f"<div class='spell-projectile'>{effect['emoji']}</div><div class='spell-impact'>{effect['emoji']}</div><div class='boss-hurt'>−{S.get('last_damage', 0)}!</div>" if effect and hurt else ""
    highlighted_id = S.get("new_gear_highlight")
    highlighted_spell = GEAR.get(highlighted_id) if highlighted_id in S["gear_inventory"] else None
    new_spell_html = (
        f"<div class='battle-new-spell-banner'><strong>✨ NEW SPELL: {highlighted_spell['name']}! ✨</strong>"
        f"<span>Tap the glowing card beside your wizard to cast it! 👇</span></div>"
        if highlighted_spell else ""
    )
    warning_html = ""
    if not defeated and now < S.get("enemy_attack_start_at", 0):
        warning_html = f"<div class='battle-warning'>⚠️ Hurry! Answer math questions!<span>{castle['boss']} is starting to attack us!</span></div>"
    attack_html = f"<div class='enemy-attack enemy-attack-size-{index + 1}' aria-hidden='true'></div>" if not defeated and not hero_defeated and now >= S.get("enemy_attack_start_at", 0) else ""
    winner_html = ""
    gameover_html = ""
    if hero_defeated and hero_defeat_elapsed >= DEFEAT_ANIMATION_SECONDS:
        gameover_html = f"<div class='battle-gameover'><div style='font-size:2.4rem'>💔 ✨ 🏰</div><h2>Game Over</h2><p>Wizard {S['player']} ran out of hearts. Return home and try the adventure again!</p></div>"
    elif defeated and defeat_elapsed >= DEFEAT_ANIMATION_SECONDS:
        next_text = "Maldred is defeated and the Starwilds are safe!" if S["adventure_over"] else f"Castle {S['unlocked_world'] + 1} is open. Keep your math magic going!"
        winner_html = f"<div class='battle-winner'><div style='font-size:2.4rem'>🏆 ✨ 🎉</div><h2>Winner!</h2><p>{next_text}</p></div>"
    arena_markup = (
        f"<div class='battle-arena'>"
        f"<div class='arena-caption'>{castle['emoji']} {castle['place']} · {castle['subtitle']}</div>"
        f"{new_spell_html}{warning_html}{attack_html}{winner_html}{gameover_html}"
        f"<div class='duel'>"
        f"<div class='character player-character {'attacking' if hurt and not hero_defeated else ''} {'defeated' if hero_defeated else ''}' style='animation-delay:-{min(hero_defeat_elapsed, DEFEAT_ANIMATION_SECONDS):.2f}s'><div class='head-health'><b>Wizard {S['player']} · {S['hero_hp']} HP</b><div class='health-track'><span class='health-fill' style='width:{S['hero_hp']}%'></span></div></div><div class='sprite hero-sprite' role='img' aria-label='Wizard {S['player']}'></div><div class='char-name'>Wizard {S['player']}</div></div>"
        f"{effect_html}"
        f"<div class='character boss boss-size-{index + 1} {'hurt' if hurt else ''} {'defeated' if defeated else ''}'><div class='head-health'><b>{castle['boss']} · {S['enemy_hp']} HP</b><div class='health-track'><span class='health-fill' style='width:{enemy_ratio * 100:.1f}%'></span></div></div><div class='sprite boss-sprite' role='img' aria-label='{castle['boss']}'></div><div class='char-name'>{castle['boss']}</div></div>"
        f"</div></div>"
    )
    with st.container(key="battle_arena"):
        st.markdown(arena_markup, unsafe_allow_html=True)
        if not defeated and not hero_defeated:
            for inventory_index, spell_id in enumerate(S["gear_inventory"]):
                spell = GEAR[spell_id]
                is_new = spell_id == S.get("new_gear_highlight")
                position_x = 26 + (inventory_index // 4) * 12
                position_y = 76 - (inventory_index % 4) * 11
                if is_new:
                    st.markdown(f"<style>.st-key-battle_arena .st-key-battle_spell_{inventory_index}{{width:clamp(105px,15%,150px)!important}}.st-key-battle_arena .st-key-battle_spell_{inventory_index} button{{min-height:104px!important;border:5px solid #fff!important;background:linear-gradient(145deg,#fff9ad,#ffbe42)!important;box-shadow:0 0 0 6px #ffe24ccc,0 0 34px 15px #ffe24ccc!important;animation:new-spell-glow .9s ease-in-out infinite alternate;font-size:clamp(.78rem,1.2vw,1rem)!important;font-weight:1000!important;line-height:1.08!important;white-space:normal!important}}</style>", unsafe_allow_html=True)
                st.markdown(f"<style>.st-key-battle_arena .st-key-battle_spell_{inventory_index}{{left:{position_x}%;top:{position_y}%}}</style>", unsafe_allow_html=True)
                label = f"🌟 NEW! TAP TO CAST\n{spell['emoji']} {spell['name']}\n{spell['damage']} damage" if is_new else f"{spell['emoji']}\n{spell['name']}\n{spell['damage']} dmg"
                if st.button(label, key=f"battle_spell_{inventory_index}", help=f"Cast {spell['name']} for {spell['damage']} damage", use_container_width=True):
                    use_gear(inventory_index)
                    st.rerun()
        elif defeat_elapsed >= DEFEAT_ANIMATION_SECONDS:
            button_label = "🏝️ Keep going to the island" if not S["adventure_over"] else "📊 See the leaderboard"
            if st.button(button_label, key="defeat_continue", use_container_width=True):
                S["screen"] = "map" if not S["adventure_over"] else "leaderboard"
                S["defeat_started_at"] = 0.0
                st.rerun()
        if hero_defeated and hero_defeat_elapsed >= DEFEAT_ANIMATION_SECONDS:
            if st.button("🏠 Return to home", key="game_over_home", use_container_width=True):
                start_adventure(S["player"], int(S["math_level"]))
                st.rerun()


def render_gear_store() -> None:
    st.markdown("<div class='store-title'>🛍️ SPELL STORE</div>", unsafe_allow_html=True)
    st.markdown("<div class='store-caption'>Tap one whole spell card. Answer its math questions to get it!</div>", unsafe_allow_html=True)
    for spell_id, spell in GEAR.items():
        st.markdown(
            f"""<style>
            .st-key-get_spell_{spell_id} {{ margin:.45rem 0 .7rem!important; }}
            .st-key-get_spell_{spell_id} button {{
              display:flex!important; justify-content:flex-start!important; align-items:center!important;
              width:100%!important; min-height:142px!important; height:auto!important;
              padding:.78rem .72rem!important; border:2px solid #fff!important;
              border-left:9px solid {spell['color']}!important; border-radius:19px!important;
              color:#382e67!important; background:linear-gradient(140deg,#fffef8,#fff2ca)!important;
              box-shadow:0 5px 0 #56417a33,0 0 0 1px #e9dfc5!important;
              font-size:.84rem!important; font-weight:900!important; line-height:1.23!important;
              text-align:left!important; white-space:normal!important; overflow:visible!important;
            }}
            .st-key-get_spell_{spell_id} button * {{ white-space:normal!important; overflow:visible!important; text-overflow:clip!important; -webkit-line-clamp:unset!important; -webkit-box-orient:initial!important; }}
            .st-key-get_spell_{spell_id} button [data-testid="stMarkdownContainer"] {{ display:block!important; flex:1 1 auto!important; width:100%!important; max-width:100%!important; text-align:left!important; }}
            .st-key-get_spell_{spell_id} button p {{ margin:.18rem 0!important; text-align:left!important; white-space:normal!important; overflow:visible!important; text-overflow:clip!important; }}
            .st-key-get_spell_{spell_id} button:hover {{ transform:translateY(-3px) scale(1.015)!important; border-color:#fff!important; box-shadow:0 8px 0 #56417a33,0 0 0 5px {spell['color']}88,0 0 22px {spell['color']}99!important; }}
            @media(max-width:900px) {{ .st-key-get_spell_{spell_id} button {{ min-height:126px!important; padding:.62rem .52rem!important; font-size:.78rem!important; }} }}
            </style>""",
            unsafe_allow_html=True,
        )
        label = (
            f"**{spell['emoji']} {spell['name']}**  \n"
            f"{spell['description']}  \n"
            f"**🧠 {spell['questions']} correct answers · 💥 {spell['damage']} damage**  \n"
            "**👇 TAP TO GET THIS SPELL**"
        )
        if st.button(label, key=f"get_spell_{spell_id}", use_container_width=True):
            begin_item_challenge(spell_id)
            st.rerun()


def render_battle() -> None:
    castle = WORLDS[S["active_world"]]
    is_defeated = S["enemy_hp"] <= 0 and bool(S.get("defeat_started_at"))
    hero_defeated = S["hero_hp"] <= 0 and bool(S.get("hero_defeat_started_at"))
    title = f"{castle['boss']} is guarding {castle['subtitle']}!" if not is_defeated else f"{castle['boss']} has been defeated!"
    subtitle = "Tap a spell card in the Store to get it, then tap your glowing spell beside the wizard to cast!" if not is_defeated else "Watch the shadow wizard vanish, then head back to the island!"
    st.markdown(f"<div class='battle-heading'><div class='eyebrow'>WIZARD DUEL · CASTLE {S['active_world'] + 1}</div><h1>{title}</h1><p>{subtitle}</p></div>", unsafe_allow_html=True)
    left, right = st.columns([.72, 2.85], gap="medium")
    with left:
        if hero_defeated:
            st.markdown("<div class='store-title'>💔 GAME OVER</div><div class='notice'>Your wizard ran out of hearts. Return home to try again.</div>", unsafe_allow_html=True)
        elif is_defeated:
            st.markdown("<div class='store-title'>🏆 VICTORY!</div><div class='notice'>Great spell-casting! Your next castle is waiting on the island.</div>", unsafe_allow_html=True)
        else:
            highlighted_id = S.get("new_gear_highlight")
            if highlighted_id in S["gear_inventory"]:
                spell = GEAR[highlighted_id]
                st.markdown(
                    f"<div class='new-spell-note'>✨ NEW SPELL! ✨<br>{spell['emoji']} {spell['name']}<br>Tap its glowing card beside your wizard to cast! 👇</div>",
                    unsafe_allow_html=True,
                )
            render_gear_store()
    with right:
        render_battle_scene()


@st.fragment(run_every="1s")
def render_item_challenge() -> None:
    if S["screen"] != "spell_challenge":
        return
    update_enemy_attacks()
    if S.get("hero_defeat_started_at"):
        elapsed = time.time() - S["hero_defeat_started_at"]
        st.markdown(
            f"<div class='gameover-stage'><div class='gameover-hero' style='animation-delay:-{min(elapsed, DEFEAT_ANIMATION_SECONDS):.2f}s' role='img' aria-label='Wizard {S['player']} shrinking away'></div></div>",
            unsafe_allow_html=True,
        )
        if elapsed >= DEFEAT_ANIMATION_SECONDS:
            st.markdown(f"<div class='battle-gameover challenge-gameover'><div style='font-size:2.4rem'>💔 ✨ 🏰</div><h2>Game Over</h2><p>Wizard {S['player']} ran out of hearts. Return home and try the adventure again!</p></div>", unsafe_allow_html=True)
            if st.button("🏠 Return to home", key="game_over_home_challenge", use_container_width=True):
                start_adventure(S["player"], int(S["math_level"]))
                st.rerun()
        return
    spell_id = S["challenge_item"]
    spell = GEAR[spell_id]
    total = spell["questions"]
    index = S["challenge_index"]
    problem = S["challenge_questions"][index]
    st.markdown(f"<div class='challenge-heading'><div class='eyebrow'>THE WIZARD IS ATTACKING!</div><h1>Power up {spell['name']}!</h1><p>Answer quickly! Each shadow bolt hit takes 1 heart.</p></div>", unsafe_allow_html=True)
    hp = max(0, S["hero_hp"])
    st.markdown(f"<div class='pressure-banner'><div class='pressure-label'>🟣 {WORLDS[S['active_world']]['boss']} is casting a shadow bolt!</div><div class='attack-flash'></div><div class='pressure-hero'></div><div class='pressure-bolt'>🟣</div><div class='pressure-boss'></div><div class='pressure-health'>Wizard {S['player']} · {hp} HP<div class='health-track'><span class='health-fill' style='width:{hp}%'></span></div></div></div>", unsafe_allow_html=True)
    st.markdown(f"<div class='challenge-card' style='border-top:7px solid {spell['color']}'><div style='font-size:2.4rem'>{spell['emoji']}</div><h2>{spell['name']}</h2><p>{spell['description']}</p><span class='pill'>{spell['questions']} correct answers</span><span class='pill'>{spell['damage']} damage</span></div>", unsafe_allow_html=True)
    st.progress(index / total, text=f"{index} of {total} correct answers")
    st.markdown(f"<div class='question-box'><div class='question-caption'>Spell question {index + 1} of {total}</div><div class='challenge-math'>{problem['expression']} = ?</div></div>", unsafe_allow_html=True)
    if S.get("challenge_feedback"):
        if S["challenge_feedback"].startswith("Yes"):
            st.success(S["challenge_feedback"])
        else:
            st.info(S["challenge_feedback"])
    hint_col, blank = st.columns([1, 3])
    with hint_col:
        if st.button("💡 Counting hint", key=f"challenge_hint_{index}_{S['challenge_attempt']}"):
            st.info(problem["hint"])
    with st.container(key="challenge_answers"):
        options = st.columns(3, gap="medium")
        for col, answer in zip(options, problem["choices"]):
            with col:
                if st.button(str(answer), key=f"challenge_answer_{index}_{S['challenge_attempt']}_{answer}", use_container_width=True):
                    answer_challenge(answer)
                    st.rerun()
    if st.button("← Back to the wizard battle", key="leave_challenge", use_container_width=True):
        S["screen"] = "battle"
        S["challenge_feedback"] = ""
        st.rerun()


def render_map() -> None:
    started = bool(S.get("adventure_started_at"))
    st.markdown(
        f"<div class='drg-intro'><h1>🐉 Jensen Dragon Masters</h1>"
        f"<div class='drg-chip'>🌟 {len(S['completed_worlds'])} / 5 worlds saved</div></div>",
        unsafe_allow_html=True,
    )
    if not started and S["math_level"] < 101:
        S["math_level"] = DEFAULT_MATH_LEVEL
    cfg = MATH_LEVELS[int(S["math_level"])]
    current_max = min((5, 10, 20), key=lambda value: abs(value - cfg["max"]))
    current_op = {"add": "+", "subtract": "−", "mixed": "+/−"}[cfg["kind"]]
    with st.container(key="compact_math_pickers"):
        player_col, range_col, operation_col = st.columns([1, 1.5, 1.1], gap="small", vertical_alignment="center")
        with player_col:
            selected_player = st.radio(
                "Dragon Master", ["Kate", "Lola"], index=0 if S["player"] == "Kate" else 1,
                key="dragon_player_bubbles", horizontal=True, label_visibility="collapsed", disabled=started,
            )
        with range_col:
            maximum = st.radio(
                "Number range", [5, 10, 20], index=(5, 10, 20).index(current_max),
                format_func=lambda value: f"0–{value}", horizontal=True,
                key="math_range_bubbles", label_visibility="collapsed", disabled=started,
            )
        with operation_col:
            operation = st.radio(
                "Operation", ["+", "−", "+/−"], index=("+", "−", "+/−").index(current_op),
                key="math_operation_bubbles", horizontal=True, label_visibility="collapsed", disabled=started,
            )
    S["player"] = selected_player
    if not started:
        S["math_level"] = MATH_COMBINATIONS[(maximum, operation)]
    with st.container(key="dragon_world_map"):
        st.markdown(f"<div class='drg-map-wrap'>{globe_map()}</div>", unsafe_allow_html=True)
        for index, world in enumerate(WORLDS):
            available = index == S["unlocked_world"] and index not in S["completed_worlds"]
            label = f"Tap World {index + 1}, {world['place']}" if available else f"World {index + 1}, {world['place']} — {'cleared' if index in S['completed_worlds'] else 'locked'}"
            if st.button(label, key=f"world_hit_{index}", disabled=not available):
                enter_world(index)
                st.rerun()

    if S.get("adventure_over"):
        st.markdown("<div class='store-success'><div style='font-size:2.5rem'>🐉 🌟 🐉</div><strong>Maldred and Nightfang are defeated!</strong><br>The Starwilds are safe again!</div>", unsafe_allow_html=True)
        if st.button("🏆 See the Hall of Heroes", key="map_leaderboard", use_container_width=True):
            S["screen"] = "leaderboard"
            st.rerun()


@st.fragment(run_every="0.25s")
def render_travel() -> None:
    if S.get("screen") != "travel":
        return
    elapsed = time.time() - S.get("travel_started_at", time.time())
    world = WORLDS[S["active_world"]]
    rider_class = "rider-lola" if S["player"] == "Lola" else "rider-kate"
    st.markdown(
        f"<div class='travel-screen {rider_class}'>"
        f"<div class='travel-cloud'></div><div class='travel-copy'><div style='font-size:2.6rem'>🐉 ☁️ ✨</div>"
        f"<h1>Flying to {world['place']}!</h1><p>Hold on, Dragon Master {S['player']}!</p></div></div>",
        unsafe_allow_html=True,
    )
    if elapsed >= TRAVEL_SECONDS:
        now = time.time()
        S["enemy_attack_start_at"] = now + ATTACK_INTRO_SECONDS
        S["enemy_attack_hits"] = 0
        S["screen"] = "battle"
        st.rerun()


@st.fragment(run_every="0.5s")
def render_battle_scene() -> None:
    if S.get("screen") != "battle":
        return
    update_enemy_attacks()
    index = S["active_world"]
    world = WORLDS[index]
    now = time.time()
    enemy_down = S["enemy_hp"] <= 0 and bool(S.get("defeat_started_at"))
    enemy_down_elapsed = now - S["defeat_started_at"] if enemy_down else 0.0
    hero_down = S["hero_hp"] <= 0 and bool(S.get("hero_defeat_started_at"))
    hero_down_elapsed = now - S["hero_defeat_started_at"] if hero_down else 0.0
    rider_class = "rider-lola" if S["player"] == "Lola" else "rider-kate"
    health = max(0, min(100, int(S["hero_hp"])))
    boss_health = max(0, int(S["enemy_hp"]))
    boss_ratio = max(0.0, min(100.0, boss_health / max(1, world["hp"]) * 100))
    enemy_size = [28, 37, 46, 56, 66][index]
    enemy_factor = [.55, .72, .90, 1.08, 1.28][index]
    enemy_width = f"{enemy_size}%"
    bolt_end_x = (22 - (97.5 - enemy_size)) / enemy_size * 100
    bolt_phase = (now - float(S.get("enemy_attack_start_at", now))) % ATTACK_INTERVAL_SECONDS
    enemy_height = ["53%", "57%", "62%", "69%", "77%"][index]
    hero_hurt = now < float(S.get("hero_hurt_until", 0.0))
    enemy_hurt = now < float(S.get("enemy_hurt_until", 0.0))
    enemy_class = " defeated" if enemy_down else (" hurt" if enemy_hurt else "")
    hero_class = " defeated" if hero_down else (" hurt" if hero_hurt else "")
    warning = ""
    attack_has_started = now >= float(S.get("enemy_attack_start_at", now + 1))
    if not enemy_down and not hero_down and not attack_has_started:
        warning = f"<div class='arena-hurry'><b>🚨 QUICK, {S['player']}!</b><span>{world['boss']} is aiming a shadow bolt! Choose gear above!</span></div>"
    bolt = f"<div class='shadow-bolt' style='animation-delay:-{bolt_phase:.3f}s' aria-label='Shadow spell flying toward the hero dragon'></div>" if attack_has_started and not enemy_down and not hero_down else ""
    effect_id = S.get("last_item")
    effect_item = GEAR.get(effect_id) if now < float(S.get("last_attack_until", 0.0)) else None
    effect_html = ""
    if effect_item and effect_item["kind"] == "attack":
        effect_html = f"<div class='gear-projectile'>{effect_item['emoji']}</div><div class='gear-impact'>{effect_item['emoji']}✨</div><div class='damage-pop'>−{S.get('last_damage', 0)}!</div>"
    if now < float(S.get("heal_flash_until", 0.0)):
        effect_html += f"<div class='heal-pop'>❤️ +{S.get('last_heal', 0)}</div>"
    shield_html = "<div class='shield-aura'></div>" if S.get("shield_blocks", 0) and now < float(S.get("shield_flash_until", 0.0)) else ""
    if S.get("shield_blocks", 0) and not shield_html:
        shield_html = "<div class='shield-aura' style='opacity:.42;animation:none'></div>"
    win_overlay = ""
    game_over_overlay = ""
    if hero_down and hero_down_elapsed >= DEFEAT_ANIMATION_SECONDS:
        game_over_overlay = f"<div class='battle-game-over'><div style='font-size:2.3rem'>💔 🐉</div><h2>Game Over</h2><p>Dragon Master {S['player']} ran out of hearts. Return home and try again!</p></div>"
    arena = (
        f"<div class='dragon-arena world-{index}' style='--enemy-width:{enemy_width};--enemy-factor:{enemy_factor};--enemy-height:{enemy_height};--bolt-end-x:{bolt_end_x:.2f}%;--mouth-x:7%;--mouth-y:54%'>"
        f"<div class='arena-sky-flare'></div><div class='arena-cloud-rail'></div>"
        f"<div class='arena-world-name'>{world['emoji']} {world['place']} · {world['subtitle']}</div>"
        f"{warning}{effect_html}{shield_html}<div class='arena-ground-swoosh'></div>"
        f"<div class='dragon-rider hero {rider_class}{hero_class}'><div class='rider-health'>Dragon Master {S['player']} · {health} / 100 hearts<div class='health-track'><span class='health-fill' style='width:{health}%'></span></div></div></div>"
        f"<div class='dragon-rider enemy{enemy_class}'><div class='enemy-body'><div class='enemy-image'></div>{bolt}</div><div class='rider-health'>{world['boss']} + {world['dragon']} · {boss_health} HP<div class='health-track'><span class='health-fill' style='width:{boss_ratio:.1f}%'></span></div></div></div>"
        f"{win_overlay}{game_over_overlay}</div>"
    )
    with st.container(key="battle_stage"):
        st.markdown(arena, unsafe_allow_html=True)
        if not enemy_down and not hero_down:
            with st.container(key="ready_gear_tray"):
                # Newest gear comes first and is always centered at the top of the arena.
                order = list(reversed(range(len(S["gear_inventory"]))))
                for slot, inventory_index in enumerate(order):
                    gear_id = S["gear_inventory"][inventory_index]
                    item = GEAR[gear_id]
                    label = f"{item['emoji']} {item['label']}\n👇 TAP TO USE!"
                    if st.button(label, key=f"equip_{inventory_index}", use_container_width=True):
                        use_gear(inventory_index)
                        S["last_attack_until"] = time.time() + 1.35
                        S["enemy_hurt_until"] = time.time() + .7 if item["kind"] == "attack" else 0.0
                        S["hero_hurt_until"] = 0.0
                        st.rerun()
        if enemy_down and enemy_down_elapsed >= DEFEAT_ANIMATION_SECONDS:
            button_text = "🏆 YOU WON!\nHall of Heroes →" if S.get("adventure_over") else "🏆 YOU WON!\nNext world →"
            if st.button(button_text, key="dragon_victory_continue", use_container_width=True):
                S["screen"] = "leaderboard" if S.get("adventure_over") else "map"
                S["defeat_started_at"] = 0.0
                st.rerun()
        if hero_down and hero_down_elapsed >= DEFEAT_ANIMATION_SECONDS:
            if st.button("🏠 Return home and try again", key="dragon_game_over_home", use_container_width=True):
                start_adventure(S["player"], int(S["math_level"]))
                st.rerun()


def render_gear_store() -> None:
    with st.container(key="dragon_store"):
        columns = st.columns(len(GEAR), gap="small")
        for col, (gear_id, item) in zip(columns, GEAR.items()):
            with col:
                power = "\n+25" if item["kind"] == "heal" else f"\n{item['damage']} Damage"
                if st.button(f"{item['emoji']} {item['label']}{power}", key=f"buy_{gear_id}", use_container_width=True,
                             disabled=S["hero_hp"] <= 0 or S["enemy_hp"] <= 0):
                    begin_item_challenge(gear_id)
                    st.rerun()


def render_battle() -> None:
    world = WORLDS[S["active_world"]]
    st.markdown(f"<div class='compact-battle-heading'>🐉 World {S['active_world'] + 1} · {world['place']}</div>", unsafe_allow_html=True)
    render_gear_store()
    render_battle_scene()


@st.fragment(run_every="0.6s")
def render_item_challenge() -> None:
    if S.get("screen") != "spell_challenge":
        return
    update_enemy_attacks()
    if S.get("hero_defeat_started_at"):
        elapsed = time.time() - S["hero_defeat_started_at"]
        player_class = "player-lola" if S["player"] == "Lola" else "player-kate"
        st.markdown(f"<div class='challenge-dragon-banner {player_class}'><div class='challenge-dragon-sprite good defeated' style='animation-delay:-{min(elapsed, DEFEAT_ANIMATION_SECONDS):.2f}s'></div><div style='position:absolute;inset:0;background:#1b203533'></div></div>", unsafe_allow_html=True)
        if elapsed >= DEFEAT_ANIMATION_SECONDS:
            st.markdown(f"<div class='battle-game-over' style='position:relative;left:auto;top:auto;transform:none;margin:.5rem auto'><div style='font-size:2.3rem'>💔 🐉</div><h2>Game Over</h2><p>Dragon Master {S['player']} ran out of hearts. Return home and try again!</p></div>", unsafe_allow_html=True)
            if st.button("🏠 Return home and try again", key="challenge_game_over_home", use_container_width=True):
                start_adventure(S["player"], int(S["math_level"]))
                st.rerun()
        return
    gear_id = S["challenge_item"]
    item = GEAR[gear_id]
    total = item["questions"]
    question_index = S["challenge_index"]
    problem = S["challenge_questions"][question_index]
    world = WORLDS[S["active_world"]]
    player_class = "player-lola" if S["player"] == "Lola" else "player-kate"
    hp = max(0, min(100, int(S["hero_hp"])))
    st.markdown(f"<div class='compact-battle-heading'>{item['emoji']} Power up · {S['player']}</div>", unsafe_allow_html=True)
    st.markdown(
        f"<div class='challenge-dragon-banner {player_class}'>"
        f"<div class='challenge-dragon-sprite good'></div><div class='challenge-dragon-sprite bad'><div class='enemy-image'></div><div class='shadow-bolt'></div></div>"
        f"<div class='challenge-hp'>Dragon Master {S['player']} · {hp} hearts<div class='health-track'><span class='health-fill' style='width:{hp}%'></span></div></div></div>",
        unsafe_allow_html=True,
    )
    st.progress(question_index / total, text=f"{question_index} / {total}")
    st.markdown(f"<div class='question-box'><div class='question-caption'>Dragon math · Question {question_index + 1} of {total}</div><div class='challenge-math'>{problem['expression']} = ?</div></div>", unsafe_allow_html=True)
    if S.get("challenge_feedback"):
        if S["challenge_feedback"].startswith("Yes"):
            st.success(S["challenge_feedback"])
        else:
            st.info(S["challenge_feedback"])
    with st.container(key="challenge_answers"):
        options = st.columns(3, gap="medium")
        for col, answer in zip(options, problem["choices"]):
            with col:
                if st.button(str(answer), key=f"challenge_answer_{question_index}_{S['challenge_attempt']}_{answer}", use_container_width=True):
                    answer_challenge(answer)
                    st.rerun()
    hint_col, _ = st.columns([1, 3])
    with hint_col:
        if st.button("💡 Counting hint", key=f"challenge_hint_{question_index}_{S['challenge_attempt']}"):
            st.info(problem["hint"])
    if st.button("← Back to the dragon battle", key="leave_challenge", use_container_width=True):
        S["screen"] = "battle"
        S["challenge_feedback"] = ""
        st.rerun()


def render_leaderboard() -> None:
    st.markdown("<div class='dragon-battle-title'><div class='eyebrow'>THE STARWILDS · HALL OF HEROES</div><h1>🏆 Dragon Master Leaderboard</h1><p>Math skills, hearts saved, and speedy flying earn a high score!</p></div>", unsafe_allow_html=True)
    latest = S.get("latest_run")
    if latest:
        cols = st.columns(4, gap="small")
        for col, (value, label) in zip(cols, [(f"🐉 {latest['player']}", "Dragon Master"), (latest["difficulty"], "Math level"), (f"💚 {latest['ending_health']} / 100", "Hearts left"), (latest["time"], "Adventure time")]):
            with col:
                st.markdown(f"<div class='leaderboard-summary'><span class='summary-value'>{value}</span><span class='summary-label'>{label}</span></div>", unsafe_allow_html=True)
        st.success(f"🌟 {latest['player']} finished with **{latest['score']:,} points**!")
    else:
        st.info("Finish all five dragon worlds to add your first score to the Hall of Heroes.")
    entries = S.get("leaderboard_entries", [])
    if entries:
        rows = [{"Rank": i, "Name": row["player"], "Difficulty": row["difficulty"], "Ending health": f"{row['ending_health']} / 100", "Time": row["time"], "Score": row["score"]} for i, row in enumerate(entries[:10], 1)]
        st.dataframe(rows, use_container_width=True, hide_index=True, height=min(430, 48 + 36 * len(rows)))
    else:
        st.markdown("<div class='notice'>Your first completed adventure will appear here!</div>", unsafe_allow_html=True)
    st.caption("Score = math difficulty × 1,000 + ending hearts × 50 + speed bonus (1 point for each second under 30 minutes).")
    if st.button("🔁 Fly a new adventure", key="new_adventure", type="primary", use_container_width=True):
        start_adventure(S["player"], int(S["math_level"]))
        st.rerun()


def reset_scroll_on_navigation() -> None:
    navigation = (S.get("screen"), int(S.get("active_world", 0)))
    if S.get("_last_navigation") == navigation:
        return
    S["_last_navigation"] = navigation
    # This zero-height script only touches this app's own scroll containers.
    script = """<script>
    function resetGameScroll() {
      const doc = window.parent.document;
      window.parent.scrollTo({top:0,left:0,behavior:'instant'});
      doc.querySelectorAll('[data-testid="stMain"], [data-testid="stAppViewContainer"], .main, .block-container').forEach(el => {el.scrollTop=0;});
    }
    resetGameScroll();
    [80,220,450].forEach(ms=>setTimeout(resetGameScroll,ms));
    </script>"""
    script = script.replace("<script>", f"<script>/* {navigation!r} */")
    with st.container(key="navigation_reset"):
        if hasattr(st, "iframe"):
            st.iframe(script, height=1, width=1)
        else:
            components.html(script, height=1, width=1)


def render_app() -> None:
    reset_scroll_on_navigation()
    if S.get("screen") == "spell_challenge" and S.get("challenge_item") not in GEAR:
        S["screen"] = "map"
    if int(S.get("active_world", 0)) not in range(len(WORLDS)):
        S["active_world"] = 0
    if S["screen"] == "home":
        # The island map is now the opening screen; retain compatibility with
        # sessions that were sitting on the older start page during deployment.
        S["screen"] = "map"
    if S["screen"] == "map":
        render_map()
    elif S["screen"] == "travel":
        render_travel()
    elif S["screen"] == "battle":
        render_battle()
    elif S["screen"] == "spell_challenge":
        render_item_challenge()
    elif S["screen"] == "leaderboard":
        render_leaderboard()
    else:
        S["screen"] = "map"
        st.rerun()


render_app()
