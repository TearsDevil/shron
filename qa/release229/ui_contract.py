"""Directed mobile checks QA027/040/041; real server payload, read-only scrolling.
Called by the existing loopback UI acceptance harness, not from production.
"""
def check_hud(page):
    row=page.locator('.hud218-meter-row')
    time=page.locator('[data-hud218-time]')
    row.wait_for();time.wait_for(); assert row.locator('[role=meter]').count()==2
    box=row.bounding_box(); clock=time.bounding_box()
    overlap=max(0,min(box['x']+box['width'],clock['x']+clock['width'])-max(box['x'],clock['x']))*max(0,min(box['y']+box['height'],clock['y']+clock['height'])-max(box['y'],clock['y']))
    assert overlap==0,{'meters':box,'time':clock}
    return {'meters':box,'time':clock,'intersection':overlap,'viewport':page.viewport_size}

def check_story(page,expected,pending_posts):
    frame=page.locator('[data-story220-inline] .story220-reader')
    frame.wait_for()
    assert frame.count()==1, 'Duplicate current event reading panel'
    scroller=frame.locator('.story220-scroll')
    prose=scroller.locator('.story220-prose>p').first
    assert prose.inner_text()==expected['description'].strip(), 'Text differs from factual current server event'
    assert not page.locator('button').filter(has_text='Нет информации о других событиях').count()
    before=pending_posts()
    m=scroller.evaluate('e=>({height:e.clientHeight,scrollHeight:e.scrollHeight,scrollTop:e.scrollTop,text:e.innerText,style:getComputedStyle(e).overflowY})')
    assert m['height']>0 and m['style'] in ('auto','scroll')
    scroller.evaluate('e=>{e.scrollTop=e.scrollHeight;e.dispatchEvent(new Event("scroll"))}')
    page.wait_for_timeout(150)
    after=scroller.evaluate('e=>({scrollTop:e.scrollTop,height:e.clientHeight,scrollHeight:e.scrollHeight})')
    assert after['scrollTop']>=max(0,after['scrollHeight']-after['height']-2),'Cannot reach actual end'
    if m['scrollHeight']-m['height']>1:
        assert frame.locator('.story220-scroll-track').is_visible(), 'Passive scroll indicator missing'
    assert pending_posts()==before, 'Reading sent a gameplay request'
    return {'event':expected['id'],'title':expected['title'],'text':expected['description'],'before':m,'after':after,'scrollable':m['scrollHeight']-m['height']>1,'postsWhileReading':pending_posts()-before}
