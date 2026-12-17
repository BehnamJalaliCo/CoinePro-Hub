import asyncio
import json
from types import SimpleNamespace as NS
from hq_egress.substitutes_web import web, WebIn


def test_image_lock_is_shared():
    async def run():
        lock = asyncio.Lock()
        await lock.acquire()
        recipe = NS(version='2026-12-13.3', tasks={'image':NS(), 'cover':NS(), 'slides':NS()})
        st = NS(settings=NS(web_file_bytes=1_000_000), recipes={'chatgpt-web':recipe},
                web_locks={'chatgpt-web':lock})
        request = NS(app=NS(state=NS(egress=st)))
        async def send(task, account='gemini-web', **kw):
            result = await web(WebIn(prompt='test', task=task, account=account, **kw), request)
            return json.loads(result.body)['error']
        for task in ('image','cover','slides'):
            assert await send(task) == 'busy'
            assert await send(task, 'chatgpt-web') == 'busy'
        assert await send('image', spooled=['unknown.png']) == 'unsupported'
        recipe.version = 'old'
        assert await send('image') == 'off'
    asyncio.run(run())
