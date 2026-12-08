#!/usr/bin/env python3
"""Validate Tongdui-specific computed geometry and Package fade contracts."""

from __future__ import annotations

import argparse
import html as html_module
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time


MAC_CHROME = pathlib.Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
DEFAULT_CONTRACT = pathlib.Path(__file__).parents[1] / "references" / "tongdui-render-contract.json"


def load_json(path: pathlib.Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def chrome_path() -> pathlib.Path | None:
    candidate = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    return pathlib.Path(candidate) if candidate else (MAC_CHROME if MAC_CHROME.is_file() else None)


def build_probe(plan: dict, manifest: dict, contract: dict) -> str:
    modern_composition_probe = (pathlib.Path(__file__).parents[2] / 'hotel-poster-full-poster/scripts/modern_composition_probe.js').read_text(encoding='utf-8')
    modern_style_probe = (pathlib.Path(__file__).parents[2] / 'hotel-poster-full-poster/scripts/modern_style_probe.js').read_text(encoding='utf-8')
    package_asset = pathlib.Path(str(manifest.get("package", {}).get("asset", ""))).name
    gradient = contract.get("package_gradient_assets", {}).get(package_asset)
    theme_id = manifest.get("visual_theme", {}).get("id")
    evaluated_rules = (
        [rule["id"] for rule in contract.get("oriental_fail_closed_rules", [])]
        if theme_id == "oriental" else [rule["id"] for rule in contract.get("wild_luxury_fail_closed_rules", [])] if theme_id == "wild-luxury" else []
    )
    payload = json.dumps({
        "contract": contract,
        "gradient": gradient,
        "visual_theme": manifest.get("visual_theme", {}),
        "skus": manifest.get("package", {}).get("skus", []),
        "group_ids": [g.get("id") for g in manifest.get("exchange_groups", []) if isinstance(g, dict)],
        "zone1_sections": [
            {"module_id": module.get("id"), "section_id": module.get("section_id")}
            for module in plan.get("modules", [])
            if str(module.get("id", "")).startswith("zone1-")
        ],
        "zone1_module_binding_required": any(
            str(module.get("id", "")).startswith("zone1-")
            for module in plan.get("modules", []) if isinstance(module, dict)
        ),
        "evaluated_rules": evaluated_rules,
    }, ensure_ascii=False).replace("</", "<\\/")
    return f"""
<script id="tongdui-render-validator">
(async () => {{
  const cfg = {payload};
  if (document.fonts && document.fonts.ready) await document.fonts.ready;
  const errors = [];
  const checks = [];
  const c = cfg.contract;
  const near = (a,b,t=c.tolerance_px) => Math.abs(Number(a)-Number(b)) <= Number(t);
  const fail = (rule,message) => errors.push({{rule,message}});
  {modern_composition_probe}
  {modern_style_probe}
  validateModernComposition(fail, checks);
  if (cfg.visual_theme.id==='modern') validateModernStyle(fail, checks);
  const visible = node => {{
    const r=node.getBoundingClientRect(), s=getComputedStyle(node);
    return r.width>0 && r.height>0 && s.display!=='none' && s.visibility!=='hidden' && Number(s.opacity)>0;
  }};
  const normalizedText = value => String(value||'').replace(/\s+/g,'').trim();
  const fontLoaded = (family,size=44) => {{
    try {{
      if (!document.fonts) return false;
      const clean=String(family).replace(/["']/g,'').trim().toLowerCase();
      const registered=[...document.fonts].some(face=>String(face.family).replace(/["']/g,'').trim().toLowerCase()===clean && face.status==='loaded');
      if (registered) return true;
      if (!document.fonts.check(`${{size}}px "${{family}}"`)) return false;
      const canvas=document.createElement('canvas'), ctx=canvas.getContext('2d'), sample='酒店通兑Wm宽窄0123456789';
      const width=font=>{{ctx.font=`${{size}}px ${{font}}`;return ctx.measureText(sample).width;}};
      const mono=width('monospace'), serif=width('serif');
      return Math.abs(width(`"${{family}}",monospace`)-mono)>.1 && Math.abs(width(`"${{family}}",serif`)-serif)>.1;
    }}
    catch (_) {{ return false; }}
  }};
  const poster=document.querySelector('.poster');
  const groups=[...document.querySelectorAll('[data-exchange-group]')].filter(visible);
  const zone1Sections=[...document.querySelectorAll('[data-zone1-section-id]')].filter(visible);
  const expectedZone1=(cfg.zone1_sections||[]).map(item=>String(item.section_id||'').trim());
  const actualZone1=zone1Sections.map(node=>String(node.dataset.zone1SectionId||'').trim());
  if (cfg.zone1_module_binding_required && (expectedZone1.some(id=>!id) || new Set(expectedZone1).size!==expectedZone1.length))
    fail('TD-ZONE1-MODULE-BINDING-024','planned Zone1 modules require unique non-empty section_id values');
  if (cfg.zone1_module_binding_required && new Set(actualZone1).size!==actualZone1.length)
    fail('TD-ZONE1-MODULE-BINDING-024','rendered data-zone1-section-id values must be unique');
  for (const node of cfg.zone1_module_binding_required ? zone1Sections : [])
    if (node.parentElement && node.parentElement.closest('[data-zone1-section-id]'))
      fail('TD-ZONE1-MODULE-BINDING-024',`Zone1 section ${{node.dataset.zone1SectionId||'unknown'}} is nested`);
  if (cfg.zone1_module_binding_required && JSON.stringify(actualZone1)!==JSON.stringify(expectedZone1))
    fail('TD-ZONE1-MODULE-BINDING-024',`Zone1 module/section binding mismatch: expected ${{JSON.stringify(expectedZone1)}}, got ${{JSON.stringify(actualZone1)}}`);
  for (const group of groups) {{
    const siblings=[...group.querySelectorAll('[data-zone1-section-id]')].filter(visible);
    for (let index=0;index<siblings.length-1;index+=1) {{
      const actual=siblings[index+1].getBoundingClientRect().top-siblings[index].getBoundingClientRect().bottom;
      if (!near(actual,64)) fail('TD-ZONE1-SECTION-GAP-025',`Zone1 section gap must be 64px, got ${{actual.toFixed(2)}}px`);
    }}
  }}
  if (!poster) fail('TD-POSTER-WIDTH-001','missing .poster');
  else if (!near(poster.getBoundingClientRect().width,c.poster_width_px))
    fail('TD-POSTER-WIDTH-001',`poster width must be ${{c.poster_width_px}}px`);

  const themeId=cfg.visual_theme.id;
  const theme=(c.theme_profiles||{{}})[themeId];
  if (!theme) fail('TD-THEME-006',`unknown visual theme ${{themeId}}`);
  else if (poster) {{
    const rootVariant=poster.getAttribute('data-style-variant')||'';
    if (rootVariant!==theme.root_style_variant)
      fail('TD-THEME-006',`poster data-style-variant must be "${{theme.root_style_variant}}" for ${{themeId}} theme`);
    const visibleSectionTitles=[...poster.querySelectorAll('.section-title')].filter(visible);
    const titles=[...poster.querySelectorAll('.section-title[data-module-title]')].filter(visible);
    if (visibleSectionTitles.length!==titles.length)
      fail('TD-MODULE-TITLE-007','every visible module .section-title must declare data-module-title');
    for (const title of titles) {{
      const cn=title.querySelector(':scope > h2'), en=title.querySelector(':scope > .section-title__en');
      if (!cn || !en) {{ fail('TD-MODULE-TITLE-007','module title must contain direct h2 then .section-title__en'); continue; }}
      if (cn.compareDocumentPosition(en)&Node.DOCUMENT_POSITION_PRECEDING)
        fail('TD-MODULE-TITLE-007','English subtitle must render after the Chinese title');
      const cs=getComputedStyle(cn), es=getComputedStyle(en);
      const expectedTitleWeight=themeId==='modern' && title.closest('.modern-scene--zone2') ? 600 : theme.module_title_cn_weight;
      if (!near(parseFloat(cs.fontSize),theme.module_title_cn_px) || Number(cs.fontWeight)!==expectedTitleWeight)
        fail('TD-MODULE-TITLE-007',`Chinese module title must be ${{theme.module_title_cn_px}}px/${{theme.module_title_cn_weight}}`);
      if (theme.module_title_font_family && !cs.fontFamily.includes(theme.module_title_font_family))
        fail('TD-MODULE-TITLE-007',`Chinese module title must use ${{theme.module_title_font_family}}`);
      if (theme.module_title_font_family && !fontLoaded(theme.module_title_font_family,theme.module_title_cn_px))
        fail('TD-FONT-LOAD-014',`required module-title font failed to load: ${{theme.module_title_font_family}}`);
      if (!near(parseFloat(es.fontSize),theme.module_title_en_px) || Number(es.fontWeight)!==theme.module_title_en_weight)
        fail('TD-MODULE-TITLE-007',`English module title must be ${{theme.module_title_en_px}}px/${{theme.module_title_en_weight}}`);
      const accents=[...title.querySelectorAll(':scope > .oriental-title-accent')].filter(visible);
      if (themeId==='oriental') {{
        if (accents.length!==1) fail('TD-ORIENTAL-TITLE-008','Oriental module title requires exactly one direct visible accent');
        else {{ const ar=accents[0].getBoundingClientRect(), bg=getComputedStyle(accents[0]).backgroundImage;
          if (!near(ar.width,theme.accent_width_px)||!near(ar.height,theme.accent_height_px)||!bg.startsWith('linear-gradient'))
            fail('TD-ORIENTAL-TITLE-008','Oriental title accent geometry/gradient differs from canonical component');
        }}
      }} else if (accents.length) fail('TD-THEME-LEAK-009','default theme must not render Oriental title accents');
    }}
    for (const node of [...poster.querySelectorAll((c.package_price_title_selectors||[]).join(','))].filter(visible)) {{
      const s=getComputedStyle(node), family=theme.package_price_title_font_family;
      if (family && !s.fontFamily.includes(family)) fail('TD-PACKAGE-PRICE-TITLE-FONT-015',`Package price title must use ${{family}}`);
      if (theme.package_price_title_font_weight && Number(s.fontWeight)!==theme.package_price_title_font_weight) fail('TD-PACKAGE-PRICE-TITLE-FONT-015',`Package price title must use weight ${{theme.package_price_title_font_weight}}`);
      if (theme.package_price_title_color && s.color!==theme.package_price_title_color) fail('TD-PACKAGE-PRICE-TITLE-COLOR-017',`Package price title must use ${{theme.package_price_title_color}}`);
      if (family && !fontLoaded(family,parseFloat(s.fontSize)||36)) fail('TD-FONT-LOAD-014',`required Package price-title font failed to load: ${{family}}`);
    }}
    const orientalRoomHeaders=[...poster.querySelectorAll('.oriental-room__header')].filter(visible);
    const roomHeaders=[...poster.querySelectorAll('.room__header')].filter(visible);
    if (themeId==='oriental') {{
      if (poster.querySelector('.rooms-section') && !roomHeaders.length)
        fail('TD-ORIENTAL-ROOM-010','Oriental rooms section must expose .room__header nodes');
      for (const header of roomHeaders) {{
        if (!header.classList.contains('oriental-room__header')) {{ fail('TD-ORIENTAL-ROOM-010','every room header must use .oriental-room__header'); continue; }}
        const r=header.getBoundingClientRect(), name=header.querySelector('.room__name'), meta=header.querySelector('.room__meta');
        if (!near(r.width,theme.room_header_width_px)||!near(r.height,theme.room_header_height_px)) fail('TD-ORIENTAL-ROOM-010','Oriental room header must be 710x72px');
        if (!name||!meta) fail('TD-ORIENTAL-ROOM-010','Oriental room header needs room name and meta');
        else {{ const ns=getComputedStyle(name), ms=getComputedStyle(meta);
          if (!near(parseFloat(ns.fontSize),theme.room_name_px)||Number(ns.fontWeight)!==theme.room_name_weight||!ns.fontFamily.includes('Sky Heart')) fail('TD-ORIENTAL-ROOM-010','Oriental room name typography differs from canonical asset');
          if (!near(parseFloat(ms.fontSize),theme.room_meta_px)||Number(ms.fontWeight)!==theme.room_meta_weight||!ms.fontFamily.includes('PingFang')) fail('TD-ORIENTAL-ROOM-010','Oriental room meta typography differs from canonical asset');
        }}
      }}
      const packageRoot=poster.querySelector('.package-section,.pkg-section,.pkg-dense-section');
      const packageHeaders=[...poster.querySelectorAll('.pkg-dense-head,.package-b-header--oriental,[data-package-header]')].filter(visible);
      if (packageRoot && !packageHeaders.some(n=>n.classList.contains('package-b-header--oriental')))
        fail('TD-ORIENTAL-PACKAGE-011','Oriental Package must expose canonical .package-b-header--oriental headers');
      for (const header of packageHeaders) {{
        if (!header.classList.contains('package-b-header--oriental')||!header.querySelector(':scope > .oriental-header-shape')) {{ fail('TD-ORIENTAL-PACKAGE-011','Package header must use canonical Oriental component'); continue; }}
        if (!near(header.getBoundingClientRect().height,theme.package_header_height_px)) fail('TD-ORIENTAL-PACKAGE-011','Oriental Package header must be 74px high');
        for (const copy of header.querySelectorAll('.oriental-header-copy')) {{ const s=getComputedStyle(copy);
          if (!near(parseFloat(s.fontSize),theme.package_header_copy_px)||Number(s.fontWeight)!==theme.package_header_copy_weight||!s.fontFamily.includes('Sky Heart')) fail('TD-ORIENTAL-PACKAGE-011','Oriental Package header copy differs from canonical component');
        }}
      }}
      for (const node of poster.querySelectorAll('.pkg-dense-store-name,.pkg-dense-benefit__tag,.pkg-dense-rule__key'))
        if (visible(node) && !getComputedStyle(node).fontFamily.includes('Sky Heart')) fail('TD-ORIENTAL-PACKAGE-011','Oriental Package store/category/rule labels must use Sky Heart');
      const benefitTag=poster.querySelector('.pkg-dense-benefit__tag'), ruleKey=poster.querySelector('.pkg-dense-rule__key');
      if (benefitTag && getComputedStyle(benefitTag).color!==theme.package_benefit_tag_color) fail('TD-ORIENTAL-PACKAGE-011',`Oriental benefit category color must be ${{theme.package_benefit_tag_color}}`);
      if (ruleKey && getComputedStyle(ruleKey).color==='rgba(0, 0, 0, 0)') fail('TD-ORIENTAL-PACKAGE-011','Oriental rule key color must remain visible');
      for (const node of poster.querySelectorAll('.pkg-dense-entry,.pkg-dense-benefit__items,.pkg-dense-rule__value'))
        if (visible(node) && !getComputedStyle(node).fontFamily.includes('PingFang')) fail('TD-ORIENTAL-PACKAGE-011','Oriental Package room/body copy must use PingFang');
      for (const body of poster.querySelectorAll('.pkg-dense-body')) {{ const s=getComputedStyle(body);
        if (![s.borderLeftWidth,s.borderRightWidth,s.borderBottomWidth].every(v=>near(parseFloat(v),2)) || [s.borderLeftStyle,s.borderRightStyle,s.borderBottomStyle].some(v=>v!=='solid')) fail('TD-ORIENTAL-PACKAGE-011','Oriental Layout N price-room body requires 2px solid outer stroke');
      }}
    }} else if (orientalRoomHeaders.length || [...poster.querySelectorAll('.package-b-header--oriental .oriental-header-shape')].some(visible))
      fail('TD-THEME-LEAK-009','default theme must not render Oriental room/package components');
    if (themeId==='oriental') {{
      for (const opener of poster.querySelectorAll('.zone1-opener__title,.opener__name')) {{ const s=getComputedStyle(opener);
        if (visible(opener) && (!s.fontFamily.includes('Songti SC') || !near(parseFloat(s.fontSize),44) || Number(s.fontWeight)!==700)) fail('TD-ORIENTAL-ZONE1-013','Oriental Zone1 opener must use Songti SC 44px/700');
      }}
      for (const addr of poster.querySelectorAll('.zone1-opener .heading__addr')) {{ const s=getComputedStyle(addr);
        if (visible(addr) && (!s.fontFamily.includes('PingFang') || !near(parseFloat(s.fontSize),24) || Number(s.fontWeight)!==300)) fail('TD-ORIENTAL-ZONE1-013','Oriental Zone1 address must use PingFang 24px/300');
      }}
    }}
    checks.push(`Tongdui ${{themeId}} theme and computed typography checked`);
  }}

  if(themeId==='wild-luxury' && poster){{
    for(const title of [...poster.querySelectorAll('.section-title[data-module-title]')].filter(visible)){{
      const ring=title.querySelector('h2 > .wild-title-accent'), copy=title.querySelector('h2 > .wild-title-copy'), en=title.querySelector('.section-title__en');
      if(!ring||!copy||!en){{fail('TD-WILD-TITLE-026','missing canonical Wild title children');continue;}}
      const rs=getComputedStyle(ring),es=getComputedStyle(en),cs=getComputedStyle(copy),r=ring.getBoundingClientRect();
      if(!near(r.width,24.5)||!near(r.height,24.5)||!near(parseFloat(rs.borderTopWidth),7)||Math.abs(Number(rs.opacity)-.4)>.01||rs.borderTopColor!=='rgb(143, 203, 69)'||Number(rs.zIndex)>=Number(cs.zIndex)||!es.fontFamily.includes('WildScript')||!fontLoaded('WildScript',40)||Math.abs(Number(es.opacity)-.4)>.01)fail('TD-WILD-TITLE-026','Wild ring layer/geometry/color or English font/opacity differs from registered theme');
    }}
    for(const room of poster.querySelectorAll('.rooms-section .room')){{
      const h=room.querySelector('.room__header'),n=h&&h.querySelector('.room__name'),meta=h&&h.querySelector('.room__meta'),f=room.querySelector('.room__main,.room__pair,.room__stack');
      if(!h||!n||!meta||!f){{fail('TD-WILD-ROOM-027','missing Wild room header, name/meta or photo frame');continue;}}
      const r=h.getBoundingClientRect(),fr=f.getBoundingClientRect(),ns=getComputedStyle(n),ms=getComputedStyle(meta);
      if(!near(r.width,710)||!near(r.height,76)||!near(r.left,fr.left)||!near(r.width,fr.width)||!ns.fontFamily.includes('WildRoomJun')||Number(ns.fontWeight)!==400||!fontLoaded('WildRoomJun',32)||!near(parseFloat(ms.fontSize),22)||Number(ms.fontWeight)!==400)fail('TD-WILD-ROOM-027','Wild room typography or header/photo geometry differs');
    }}
    for(const group of groups){{
      const openers=[...group.querySelectorAll('.opener__name,.zone1-opener__title')].filter(visible);
      if(!openers.length && group.querySelector('[data-zone1-section-id],.public-section'))fail('TD-WILD-ZONE1-028','narrative group lacks a registered Wild opener');
      for(const op of openers){{const s=getComputedStyle(op);if(!op.closest('[data-zone1-style="wild-luxury"]')||!s.fontFamily.includes('WildFliggy')||!fontLoaded('WildFliggy',44)||Number(s.fontWeight)!==400||![36,38,40,44].some(v=>near(v,parseFloat(s.fontSize)))||s.color!=='rgb(52, 76, 67)')fail('TD-WILD-ZONE1-028','Wild opener font/size/color or style scope differs');}}
    }}
    for(const item of poster.querySelectorAll('.notice-list .item')){{
      const st=getComputedStyle(item),tag=item.querySelector('.tag'),body=item.querySelector('.content');
      if(!tag||!body||!st.fontFamily.includes('PingFang')||!near(parseFloat(st.fontSize),24)||!near(parseFloat(st.lineHeight),36)||st.color!=='rgb(19, 58, 32)'||Number(getComputedStyle(tag).fontWeight)!==600||Number(getComputedStyle(body).fontWeight)!==400)fail('TD-WILD-NOTICE-029','Wild notice typography differs');
    }}
    checks.push('Wild module title, room, opener and notice computed styles checked');
  }}

  const actualIds=groups.map(n=>n.dataset.exchangeGroup);
  if (JSON.stringify(actualIds)!==JSON.stringify(cfg.group_ids))
    fail('TD-GROUP-ORDER-002',`rendered group order ${{JSON.stringify(actualIds)}} differs from manifest ${{JSON.stringify(cfg.group_ids)}}`);

  const skuBlocks=[...document.querySelectorAll('[data-sku-id]')].filter(visible);
  const actualSkuIds=skuBlocks.map(n=>n.dataset.skuId);
  const expectedSkuIds=cfg.skus.map(s=>s.id);
  if (JSON.stringify(actualSkuIds)!==JSON.stringify(expectedSkuIds))
    fail('TD-SKU-BINDING-012',`rendered SKU order ${{JSON.stringify(actualSkuIds)}} differs from manifest ${{JSON.stringify(expectedSkuIds)}}`);
  const packageFamilyRoot=document.querySelector('[data-package-group]');
  const sharedBenefitSkus=cfg.skus.filter(s=>s.benefit_scope==='shared');
  const sharedRuleSkus=cfg.skus.filter(s=>(s.rules_scope||(s.benefit_scope==='shared'?'shared':'sku'))==='shared');
  const sharedBenefits=packageFamilyRoot && packageFamilyRoot.querySelector('[data-package-role="benefits"][data-package-scope="shared"]');
  const sharedRules=packageFamilyRoot && packageFamilyRoot.querySelector('[data-package-role="rules"][data-package-scope="shared"]');
  if (sharedBenefitSkus.length) {{
    if (!sharedBenefits) fail('TD-SHARED-PACKAGE-018','shared Package benefits must render once at data-package-group scope');
    else {{
      const expected=sharedBenefitSkus[0].benefit_items||[];
      if (sharedBenefitSkus.some(s=>JSON.stringify(s.benefit_items||[])!==JSON.stringify(expected)))
        fail('TD-SHARED-PACKAGE-018','all shared-benefit SKUs must declare the same benefit_items');
      const actual=[...sharedBenefits.querySelectorAll('[data-benefit-item]')].map(n=>normalizedText(n.textContent));
      if (JSON.stringify(actual)!==JSON.stringify(expected.map(normalizedText)))
        fail('TD-SHARED-PACKAGE-018','group-level shared benefit items differ from manifest');
    }}
  }} else if (sharedBenefits && visible(sharedBenefits)) fail('TD-SHARED-PACKAGE-018','shared benefits rendered without a shared manifest scope');
  if (sharedRuleSkus.length) {{
    if (!sharedRules) fail('TD-SHARED-PACKAGE-018','shared Package rules must render once at data-package-group scope');
    else {{
      const expected=sharedRuleSkus[0].rule_items||[];
      if (sharedRuleSkus.some(s=>JSON.stringify(s.rule_items||[])!==JSON.stringify(expected)))
        fail('TD-SHARED-PACKAGE-018','all shared-rule SKUs must declare the same rule_items');
      const actual=[...sharedRules.querySelectorAll('[data-rule-item]')].map(n=>normalizedText(n.textContent));
      if (JSON.stringify(actual)!==JSON.stringify(expected.map(normalizedText)))
        fail('TD-SHARED-PACKAGE-018','group-level shared rule items differ from manifest');
    }}
  }} else if (sharedRules && visible(sharedRules)) fail('TD-SHARED-PACKAGE-018','shared rules rendered without a shared manifest scope');
  for (const sku of cfg.skus) {{
    const block=skuBlocks.find(n=>n.dataset.skuId===sku.id);
    if (!block) continue;
    const ownBenefits=block.querySelector('[data-package-role="benefits"]');
    if (sku.benefit_scope==='sku' && !ownBenefits) fail('TD-SKU-BINDING-012',`SKU ${{sku.id}} must close its own benefits inside the same block`);
    if (sku.benefit_scope==='shared' && ownBenefits) fail('TD-SHARED-PACKAGE-018',`SKU ${{sku.id}} must not duplicate group-level shared benefits`);
    const rulesRole=block.querySelector('[data-package-role="rules"]');
    const rulesScope=sku.rules_scope||(sku.benefit_scope==='shared'?'shared':'sku');
    if (rulesScope==='none') {{ if (rulesRole && visible(rulesRole)) fail('TD-SKU-BINDING-012',`SKU ${{sku.id}} declares no rules but renders a rules role`); }}
    else if (rulesScope==='sku' && !rulesRole) fail('TD-SKU-BINDING-012',`SKU ${{sku.id}} must close its own rules inside the same block`);
    else if (rulesScope==='shared' && rulesRole) fail('TD-SHARED-PACKAGE-018',`SKU ${{sku.id}} must not duplicate group-level shared rules`);
    const prices=[...block.querySelectorAll('[data-price-tier]')].map(n=>n.textContent.trim());
    if (JSON.stringify(prices)!==JSON.stringify(sku.price_tiers)) fail('TD-SKU-BINDING-012',`SKU ${{sku.id}} price tiers differ from manifest`);
    const inventory=[...new Set([...block.querySelectorAll('[data-inventory-ref]')].map(n=>n.dataset.inventoryRef))];
    if (JSON.stringify(inventory)!==JSON.stringify(sku.inventory_refs)) fail('TD-SKU-BINDING-012',`SKU ${{sku.id}} inventory refs differ from manifest`);
    const benefitItems=[...block.querySelectorAll('[data-benefit-item]')].map(n=>normalizedText(n.textContent));
    const ruleItems=[...block.querySelectorAll('[data-rule-item]')].map(n=>normalizedText(n.textContent));
    if (sku.benefit_scope==='sku' && JSON.stringify(benefitItems)!==JSON.stringify((sku.benefit_items||[]).map(normalizedText))) fail('TD-SKU-CONTENT-016',`SKU ${{sku.id}} benefit items differ from manifest or belong to another SKU`);
    if (rulesScope==='sku' && JSON.stringify(ruleItems)!==JSON.stringify((sku.rule_items||[]).map(normalizedText))) fail('TD-SKU-CONTENT-016',`SKU ${{sku.id}} rule items differ from manifest or belong to another SKU`);
  }}
  checks.push('SKU and shared Package price/inventory/benefit/rule ownership checked');

  if (poster) {{
    const left=poster.getBoundingClientRect().left+c.content_inset_px;
    const selectors=[...(c.zone1_frame_selectors||[]),...(c.room_frame_selectors||[])];
    for (const selector of selectors) {{
      for (const node of document.querySelectorAll(selector)) {{
        if (!visible(node)) continue;
        const r=node.getBoundingClientRect();
        if (!near(r.left,left) || !near(r.width,c.content_width_px)) {{
          fail('TD-CONTENT-ALIGN-003',`${{selector}} must render at left inset ${{c.content_inset_px}}px and width ${{c.content_width_px}}px; got left=${{(r.left-poster.getBoundingClientRect().left).toFixed(2)}} width=${{r.width.toFixed(2)}}`);
          break;
        }}
      }}
    }}
    checks.push('Tongdui Zone1/Rooms 710px alignment checked');
  }}

  if (themeId==='oriental') {{
    const familyMatches=(actual,allowed=[])=>allowed.some(name=>String(actual).toLowerCase().includes(String(name).toLowerCase()));
    for (const room of document.querySelectorAll('.rooms-section .room')) {{
      const header=room.querySelector('.oriental-room__header,.room__header');
      const frame=room.querySelector('.room__main,.room__photos');
      if (!header || !frame || !visible(header) || !visible(frame)) {{
        fail('TD-ORIENTAL-ROOM-ALIGN-019','Oriental room is missing a visible header or photo frame');
        continue;
      }}
      const h=header.getBoundingClientRect(), f=frame.getBoundingClientRect();
      if (!near(h.left,f.left) || !near(h.width,f.width))
        fail('TD-ORIENTAL-ROOM-ALIGN-019',`room header/photo edges differ: header left=${{h.left.toFixed(2)}} width=${{h.width.toFixed(2)}}, frame left=${{f.left.toFixed(2)}} width=${{f.width.toFixed(2)}}`);
    }}
    checks.push('Every Oriental room header is aligned to its rendered photo frame');

    for (const group of groups) {{
      const heading=group.querySelector('.opener__name,.exchange-heading h3');
      const bodies=[...group.querySelectorAll('.section-copy__body,.body-center-540,.zone1-five .body')].filter(visible);
      if (!heading || !visible(heading)) {{
        fail('TD-ORIENTAL-ZONE1-COVERAGE-020',`group ${{group.dataset.exchangeGroup}} lacks a visible Oriental Zone1 heading`);
      }} else {{
        const style=getComputedStyle(heading);
        if (!familyMatches(style.fontFamily,theme.zone1_heading_font_family_any)||style.fontFamily.toLowerCase().includes('fliggy'))
          fail('TD-ORIENTAL-ZONE1-COVERAGE-020',`group ${{group.dataset.exchangeGroup}} heading retains non-Oriental font ${{style.fontFamily}}`);
        if (style.color!==theme.zone1_heading_color)
          fail('TD-ORIENTAL-ZONE1-COVERAGE-020',`group ${{group.dataset.exchangeGroup}} heading color must be ${{theme.zone1_heading_color}}, got ${{style.color}}`);
      }}
      if (!bodies.length) fail('TD-ORIENTAL-ZONE1-COVERAGE-020',`group ${{group.dataset.exchangeGroup}} lacks a visible Zone1 narrative body`);
      for (const body of bodies) {{
        const style=getComputedStyle(body);
        if (!familyMatches(style.fontFamily,theme.zone1_body_font_family_any))
          fail('TD-ORIENTAL-ZONE1-COVERAGE-020',`group ${{group.dataset.exchangeGroup}} body retains non-Oriental font ${{style.fontFamily}}`);
        if (!theme.zone1_body_color_any.includes(style.color))
          fail('TD-ORIENTAL-ZONE1-COVERAGE-020',`group ${{group.dataset.exchangeGroup}} body retains non-Oriental color ${{style.color}}`);
      }}
    }}
    checks.push('Every Tongdui Zone1 group is free of default-theme computed typography and color');

    const packageNode=document.querySelector('.poster[data-style-variant="oriental"] [data-package-group],[data-package-group][data-style-variant="oriental"],.package[data-style-variant="oriental"]');
    const isLayoutN=Boolean(packageNode && packageNode.querySelector('.pkg-dense-card'));
    if (packageNode && !isLayoutN) {{
      const tags=[...packageNode.querySelectorAll('[data-oriental-role="benefit-tag"]')].filter(visible);
      if (!tags.length) fail('TD-ORIENTAL-BENEFIT-ICON-021','non-N Oriental Package has no visible benefit tags');
      for (const tag of tags) {{
        const icons=[...tag.querySelectorAll('[data-benefit-icon]')].filter(visible);
        if (icons.length!==1)
          fail('TD-ORIENTAL-BENEFIT-ICON-021',`benefit tag "${{normalizedText(tag.textContent)}}" must contain exactly one visible semantic icon, got ${{icons.length}}`);
      }}
      checks.push('Every non-N Oriental Package benefit tag contains one visible semantic icon');
    }}
  }}

  const visualBottom = root => {{
    const candidates=[...root.querySelectorAll('.room__photos,.room__main,.room__pair,[data-zone1-section-id],.tier-rules,.benefits')].filter(visible);
    return candidates.length ? Math.max(...candidates.map(n=>n.getBoundingClientRect().bottom)) : root.getBoundingClientRect().bottom;
  }};
  const firstVisible = root => [...root.children].find(visible);
  const gap = (from,to,label) => {{
    if (!from || !to) return fail('TD-MODULE-GAP-004',`${{label}} boundary nodes missing`);
    const actual=to.getBoundingClientRect().top-visualBottom(from);
    if (!near(actual,c.module_gap_px)) fail('TD-MODULE-GAP-004',`${{label}} gap must be ${{c.module_gap_px}}px, got ${{actual.toFixed(2)}}px`);
  }};
  const packageRoot=document.querySelector('.package-section,.pkg-section,.pkg-dense-section,[data-package-group]');
  if (themeId!=='modern' && packageRoot && groups[0]) gap(packageRoot,firstVisible(groups[0]),'package-first-group');
  (themeId==='modern'?[]:groups).forEach((group,index)=>{{
    const zone=[...group.querySelectorAll('[data-zone1-section-id]')].filter(visible);
    const rooms=group.querySelector('.rooms-section');
    const roomsTitle=rooms && firstVisible(rooms);
    if (zone.length && roomsTitle) {{
      const actual=roomsTitle.getBoundingClientRect().top-zone[zone.length-1].getBoundingClientRect().bottom;
      if (!near(actual,c.module_gap_px)) fail('TD-MODULE-GAP-004',`group ${{group.dataset.exchangeGroup}} zone1-rooms gap must be ${{c.module_gap_px}}px, got ${{actual.toFixed(2)}}px`);
    }}
    if (index+1<groups.length) gap(group,firstVisible(groups[index+1]),`group ${{index+1}}-group ${{index+2}}`);
  }});
  const notice=document.querySelector('.notice-section');
  if (themeId!=='modern' && groups.length && notice) gap(groups[groups.length-1],firstVisible(notice),'last-group-notice');
  checks.push('Tongdui visible module boundaries checked without padding accumulation');

  if (cfg.gradient) {{
    const node=document.querySelector(cfg.gradient.selector);
    if (!node) fail('TD-PACKAGE-GRADIENT-005',`missing ${{cfg.gradient.selector}} for selected Package asset`);
    else {{
      const image=getComputedStyle(node).backgroundImage;
      const stopRe=/rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*([0-9.]+))?\s*\)\s*([0-9.]+)%/g;
      const stops=[...image.matchAll(stopRe)].map(m=>({{rgb:m.slice(1,4).map(Number),alpha:m[4]===undefined?1:Number(m[4]),pos:Number(m[5])}}));
      const solid=Number(cfg.gradient.solid_until_percent), end=Number(cfg.gradient.fade_to_percent);
      if (!image.startsWith('linear-gradient') || stops.length<3)
        fail('TD-PACKAGE-GRADIENT-005','benefits background must remain a measurable linear gradient');
      else if (!near(stops[0].pos,0) || !near(stops[1].pos,solid) || !near(stops.at(-1).pos,end) || !near(stops.at(-1).alpha,cfg.gradient.end_alpha,.01))
        fail('TD-PACKAGE-GRADIENT-005',`benefits gradient must keep solid 0-${{solid}}% then fade to alpha ${{cfg.gradient.end_alpha}} at ${{end}}%`);
      else if (stops[0].alpha!==1 || stops[1].alpha!==1 || stops[0].rgb.join(',')!==stops[1].rgb.join(','))
        fail('TD-PACKAGE-GRADIENT-005','benefits solid region must use the same opaque color at 0% and the frozen solid stop');
      checks.push('Package benefits solid/fade ratio and transparent endpoint checked');
    }}
  }}
  const report={{stage:'render',status:errors.length?'failed':'passed',evaluated_rules:cfg.evaluated_rules,checks,errors}};
  const pre=document.createElement('pre');pre.id='tongdui-render-report';pre.textContent=JSON.stringify(report);document.body.appendChild(pre);
}})();
</script>
"""


def validate(html_path: pathlib.Path, plan_path: pathlib.Path, manifest_path: pathlib.Path, contract_path: pathlib.Path, report_path: pathlib.Path | None) -> int:
    chrome = chrome_path()
    if not chrome:
        print("[FAIL] Chrome/Chromium is required for Tongdui computed-layout validation", file=sys.stderr)
        return 2
    source = html_path.read_text(encoding="utf-8")
    probe = build_probe(load_json(plan_path), load_json(manifest_path), load_json(contract_path))
    if not re.search(r"</body>", source, re.I):
        print("[FAIL] HTML is missing </body>", file=sys.stderr)
        return 2
    target = re.sub(r"</body>", lambda _: probe + "\n</body>", source, count=1, flags=re.I)
    temp_path = html_path.with_name(f".{html_path.stem}.tongdui-render-validator.html")
    try:
        temp_path.write_text(target, encoding="utf-8")
        with tempfile.TemporaryDirectory(prefix="tongdui-chrome-profile-") as profile:
            node = shutil.which("node")
            runner = pathlib.Path(__file__).with_name("tongdui_probe_runner.cjs")
            playwright = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent/node_modules/playwright")
            if node and runner.is_file() and playwright.is_dir():
                result = subprocess.run([node, str(runner), str(chrome), temp_path.resolve().as_uri()], text=True, capture_output=True, timeout=50)
            else:
                result = subprocess.run([
                    str(chrome), "--headless", "--disable-gpu", "--no-sandbox", "--allow-file-access-from-files",
                    f"--user-data-dir={profile}", "--disable-background-networking", "--disable-component-update",
                    "--no-first-run", "--no-default-browser-check", "--window-size=900,1200",
                    "--virtual-time-budget=1200", "--dump-dom", temp_path.resolve().as_uri(),
                ], text=True, capture_output=True, timeout=30)
    finally:
        temp_path.unlink(missing_ok=True)
    match = re.search(r'<pre id="tongdui-render-report">(.*?)</pre>', result.stdout, re.S | re.I)
    if not match:
        message = f"Tongdui render probe produced no report: {result.stderr.strip()}"
        if report_path:
            theme_id = load_json(manifest_path).get("visual_theme", {}).get("id")
            contract = load_json(contract_path)
            evaluated_rules = [
                rule["id"] for rule in contract.get("oriental_fail_closed_rules", [])
            ] if theme_id == "oriental" else [rule["id"] for rule in contract.get("wild_luxury_fail_closed_rules", [])] if theme_id == "wild-luxury" else []
            report_path.write_text(json.dumps({
                "stage": "render", "status": "failed", "evaluated_rules": evaluated_rules,
                "checks": [], "errors": [{"rule": "TD-RENDER-REPORT-022", "message": message}],
                "html": str(html_path), "validated_at_ns": time.time_ns(),
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[FAIL] {message}", file=sys.stderr)
        return 2
    report = json.loads(html_module.unescape(match.group(1)))
    report.update({"html": str(html_path), "validated_at_ns": time.time_ns()})
    if report_path:
        report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if report["status"] != "passed":
        for error in report["errors"]:
            print(f"[FAIL] {error['rule']}: {error['message']}", file=sys.stderr)
        return 2
    print(f"[ok] Tongdui rendered contract passed: {html_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--html", required=True, type=pathlib.Path)
    parser.add_argument("--plan", required=True, type=pathlib.Path)
    parser.add_argument("--manifest", required=True, type=pathlib.Path)
    parser.add_argument("--contract", type=pathlib.Path, default=DEFAULT_CONTRACT)
    parser.add_argument("--report", type=pathlib.Path)
    args = parser.parse_args()
    try:
        return validate(args.html.resolve(), args.plan.resolve(), args.manifest.resolve(), args.contract.resolve(), args.report.resolve() if args.report else None)
    except (OSError, ValueError, json.JSONDecodeError, subprocess.TimeoutExpired) as exc:
        if args.report:
            evaluated_rules = []
            try:
                manifest = load_json(args.manifest.resolve())
                contract = load_json(args.contract.resolve())
                if manifest.get("visual_theme", {}).get("id") == "oriental":
                    evaluated_rules = [rule["id"] for rule in contract.get("oriental_fail_closed_rules", [])]
            except (OSError, ValueError, json.JSONDecodeError):
                pass
            args.report.resolve().write_text(json.dumps({
                "stage": "render", "status": "failed", "evaluated_rules": evaluated_rules,
                "checks": [],
                "errors": [{"rule": "TD-RENDER-EXEC-023", "message": str(exc)}],
                "html": str(args.html.resolve()), "validated_at_ns": time.time_ns(),
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[FAIL] Tongdui render validator input error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
