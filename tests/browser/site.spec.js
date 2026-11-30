const {test, expect} = require('@playwright/test');
for (const edition of ['index.html','tldr.html']) {
  test(`${edition}: metrics, navigation and relation controls`, async ({page}) => {
    const errors=[]; page.on('pageerror',e=>errors.push(e.message));
    await page.goto('/'+edition);
    await expect(page.locator('h1')).toBeVisible();
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2)).toBe(true);
    for (const metric of ['likes','views','discussions','reposts']) {
      const tab=page.locator(`[data-engagement-tab="${metric}"]`);
      await tab.click(); await expect(tab).toHaveAttribute('aria-selected','true');
      const panel=page.locator(`#engagement-${metric}`); await expect(panel).toBeVisible();
      const values=await panel.locator('[data-metric-value]').evaluateAll(rows=>rows.map(r=>Number(r.dataset.metricValue)));
      expect(values).toEqual([...values].sort((a,b)=>b-a));
      const button=panel.locator('[data-engagement-expand]');
      if(await button.count()) {
        await button.click(); await expect(button).toHaveAttribute('aria-expanded','true');
        await expect(panel.locator('.engagement-row').last()).toBeVisible();
        await button.click(); await expect(button).toHaveAttribute('aria-expanded','false');
      }
      const original=panel.getByRole('link',{name:'原帖',exact:true}).first();
      if(await original.count()) await expect(original).toHaveAttribute('href',/^https:\/\/x.com\/.+\/status\/\d+$/);
    }
    await page.locator('[data-engagement-tab="likes"]').focus();
    await page.keyboard.press('ArrowRight');
    await expect(page.locator('[data-engagement-tab="discussions"]')).toHaveAttribute('aria-selected','true');
    await page.locator('#networkLocate').selectOption('huang');
    await expect(page.locator('[data-map-node="huang"]')).toHaveClass(/is-selected/);
    await page.locator('#networkRelated button').first().click();
    await expect(page.locator('[data-relation-record]:visible')).toHaveCount(1);
    await expect(page.locator('[data-relation-record]:visible a[href^="https:"]').first()).toBeVisible();
    const map=page.locator('#relationshipMap'); const before=await map.getAttribute('viewBox');
    await page.locator('[data-map-zoom="in"]').click();
    expect(await map.getAttribute('viewBox')).not.toBe(before);
    await page.locator('#networkFullscreen').click();
    await expect(page.locator('#networkFullscreen')).toHaveAttribute('aria-pressed','true');
    await page.locator('#networkFullscreen').click();
    await expect(page.locator('#networkFullscreen')).toHaveAttribute('aria-pressed','false');
    if(edition==='index.html') {
      await page.locator('#timelineSearch').fill('Megaspeed');
      await expect(page.locator('.event:visible').first()).toContainText(/Megaspeed/i);
      await page.locator('#timelineSearch').fill('nonexistent-unique-record-xyz');
      await expect(page.locator('#timelineEmpty')).toBeVisible();
      await page.locator('#timelineReset').click();
      await expect(page.locator('.event:visible').first()).toBeVisible();
    }
    const next=edition==='index.html'?'tldr.html':'index.html';
    await page.locator('.edition-tabs').getByRole('link',{name:edition==='index.html'?'TL;DR 速读':'完整版',exact:true}).click();
    await expect(page).toHaveURL(new RegExp(next.replace('.','\\.')+'$'));
    expect(errors).toEqual([]);
  });
  test(`${edition}: legacy anchors open relation details`,async({page})=>{
    await page.goto('/'+edition+'#relation-board-huang');
    await expect(page.locator('#relation-board-huang')).toBeVisible();
    await expect(page.locator('#relation-board-huang')).toHaveAttribute('open','');
  });
}
