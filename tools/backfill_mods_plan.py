import json
from pathlib import Path
BASE = Path(__file__).resolve().parent
items = {a["bvid"]: a for a in json.loads((BASE / "backfill_mods_items.json").read_text())}

HDR = "原视频使用的模组/皮肤清单（来自原作者）："
def C(*lines): return "\n".join([HDR, *lines])

plan = {
# --- "Mods:" / "Mods Used:" description lists ---
"BV1Yp1Tz6EeX": C("Randis Halloween Mod","Outdoor Decor by Glitch_DK","Wall'n'Floor Decor by Glitch_DK","JVH Landscaping","JVH Garden Deco","Frankis Garden Deco","Klinger Additional Rustic Skins","Circa's RP Deco"),
"BV19H1TzgEUD": C("Frontier skin from BTT","Outdoor Decor by Glitch_DK","Wall'n'Floor Decor by Glitch_DK","JVH Landscaping","JVH Garden Deco","Frankis Garden Deco","Klinger Additional Rustic Skins","Circa's RP Deco"),
"BV1Qx1TzqEEB": C("Wild Water","Golden Dynasty - Eastern Cosmetics Pack","Botanist Catalogue - Custom Cosmetics","Sculptures Catalogue - Custom Cosmetics","Outdoor Decor by Glitch_DK","Wall'n'Floor Decor by Glitch_DK","JVH Landscaping","JVH Garden Deco","Frankis Garden Deco","Klinger Additional Rustic Skins","Circa's RP Deco"),
"BV1Gs1TzuEVz": C("Castle Craft Structure Skins","Castles, Keeps And Forts - CKF","Klinger Additional Rustic Skins","Outdoor Decor by Glitch_DK","Wall'n'Floor Decor by Glitch_DK","JVH Landscaping","JVH Garden Deco","Frankis Garden Deco","Circa's RP Deco"),
"BV1dj1TzCEqg": C("Castles, Keeps And Forts - CKF","Outdoor Decor by Glitch_DK","Wall'n'Floor Decor by Glitch_DK","JVH Landscaping","JVH Garden Deco","Frankis Garden Deco","Circa's RP Deco"),
"BV1oj1TzCEL7": C("Castle Craft Structure Skins","Castles, Keeps And Forts - CKF","Klinger Additional Rustic Skins","Outdoor Decor by Glitch_DK","Wall'n'Floor Decor by Glitch_DK","JVH Landscaping","JVH Garden Deco","Frankis Garden Deco","Circa's RP Deco","Frontier Skin (bobs tall tales)"),
"BV1oL1Tz5Eks": C("Roman Structure Skins","Astraeos Structures - Custom Cosmetics","Botanist Catalogue - Custom Cosmetics","Outdoor Decor by Glitch_DK","Wall'n'Floor Decor by Glitch_DK","JVH Landscaping","JVH Garden Deco","Frankis Garden Deco","Klinger Additional Rustic Skins","Circa's RP Deco"),
"BV1B5kpznEoF": C("Klinger Additional Rustic Skins","Outdoor Decor by Glitch_DK","Wall'n'Floor Decor by Glitch_DK","JVH Landscaping","JVH Garden Deco","Circa's RP Deco"),
"BV1sNkszNE1T": C("Roman Structure Skins","Astraeos Structures - Custom Cosmetics","Botanist Catalogue - Custom Cosmetics","Outdoor Decor by Glitch_DK","Wall'n'Floor Decor by Glitch_DK","JVH Landscaping","JVH Garden Deco","Frankis Garden Deco","Klinger Additional Rustic Skins","Circa's RP Deco","Water Blocks"),
"BV1JHkSz8EPJ": C("Victorian Sci-fi Structure Set","Frontier Skins (BTT)","JVH Landscaping","JVH Garden Deco"),
"BV1grkSz2ELq": C("Elven Structure Skins by kocielapki","Klinger Additional Rustic Skins","Outdoor Decor by Glitch_DK","Wall'n'Floor Decor by Glitch_DK","JVH Landscaping","JVH Garden Deco","Circa's RP Deco"),
# --- LolsAtLance "Mods used for decoration" lists (his usage notes kept) ---
"BV1ax1TzBEJp": C("Mods used for decoration (not required for the main build):","Wall 'N' Floor Decor - For Wall Mounts and Rugs","Castle Craft - For Furniture and Skin","Klingers Rustic Build - For Lights and Elevator","Western Decor - For Hay","Visual Storage - For Crane and Resource Storage"),
"BV14pkxzrEo1": C("Mods used for decoration (not required for the main build):","Wall 'N' Floor Decor - For Wall Mounts and Rugs","Castle Craft - For Furniture and Skin","Klingers Rustic Build - For Lights and Elevator","Astraeos Structure Skin - For Skins on Grill/Fridge","Visual Storage - For Crane and Resource Storage"),
"BV1HXkszAEAE": C("Mods used for decoration (not required for the main build):","Wall 'N' Floor Decor - For Rug","Castle Craft - For Furniture and Skin","Klingers Rustic Build - For Lights and Elevator","JVH Landscaping - For Plants"),
"BV1HikUzwEiZ": C("Mods used for decoration (not required for the main build):","Lost Colony Structures from DLC","Castle Craft Decor","JVH Landscaping for Plants"),
# --- Chasun_ labeled link blocks (source gives the link under a MOD'S / SKINS-MODS header) ---
"BV1DVkxzmEBh": C("https://www.curseforge.com/ark-survival-ascended/mods/chasuns-building-helper"),
"BV11NkszNEHy": C("https://www.curseforge.com/ark-survival-ascended/mods/ancienthightech"),
# --- Klinger "Mod Featured:" single-mod builds ---
"BV1dEkpz2EdA": C("Klinger Additional Rustic Building"),
"BV1jEkpzmER1": C("Klinger Additional Rustic Building"),
# --- Etholdir pinned-comment skins list (skins entries only) ---
"BV1EXkazLEmj": C("Frontier Skin","Arkitect's Paradise","Golden Dynasty","Modern Structures","LF Structure Skin - Seamless Wall","Modern Concrete Structure Skin"),
# --- Etholdir description one-line "Cosmetics used:" list ---
"BV1kekUzaETE": C("Arkitect's Paradise","Modern Structures","LF Seamless"),
# --- challenge video pinned comment (participant's build) ---
"BV1x4C3ziEpT": C("Skins used - Cozy Cabins, Golden Dynasty, Elven Structures","Mods - JVH Landscaping, Castle Craft, Castles Keeps & Forts"),
}

out = []
for bv, text in plan.items():
    a = items[bv]
    assert len(text) <= 1000, (bv, len(text))
    out.append({"bvid": bv, "aid": a["aid"], "title": a["title"], "source_id": a["source_id"],
                "comment_text": text})
(BASE / "backfill_mods_plan.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print("planned posts:", len(out))
for o in out: print(o["bvid"], len(o["comment_text"]), "chars |", o["title"])
