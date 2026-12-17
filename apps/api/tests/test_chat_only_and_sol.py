from hq_api.domain import servers, substitutes as S
from hq_api.agents.clients import _current_model


def test_native_chat_only():
    for player in ('gpt', 'gemini', None):
        req = S.CallIn(seat='creative', player=player, input_md='test', kind='image', placement='other')
        assert req.player == 'gpt'
    notes = {'image_mode':'Chat', 'image_model_slug':'gpt-6-pro', 'image_model':'6 Pro'}
    ans = {'notes':notes, 'recipe_version':'2026-12-13.3'}
    assert S.chat_receipt('chatgpt-web', ans)['engine'] == 'chatgpt-web/chat'
    assert not S.chat_receipt('gemini-web', ans)
    assert not S.chat_receipt('chatgpt-web', {**ans, 'recipe_version':'old'})
    notes['image_mode']='Work'
    assert not S.chat_receipt('chatgpt-web', ans)
    notes.update(image_mode='ChatGPT', image_model_slug='gpt-6-2-instant', image_model='Instant')
    assert not S.chat_receipt('chatgpt-web', ans)
    notes['image_model_fallback']='pro_message_limit'
    assert S.chat_receipt('chatgpt-web', ans)['model'] == 'gpt-6-2-instant'


def test_old_workshop_job_names():
    for model in ('claude-opus-5-5','claude-sonnet-5-5','claude-haiku-5-5','sonnet','opus',None,''):
        args = {'model':model, 'workspace':'W-002425'}
        assert servers.is_codex_job({'kind':'claude', 'args':args})
        assert not servers.is_codex_job({'kind':'claude', 'args':{'model':model}})
        if model:
            assert _current_model({'model':model})['model'] == 'gpt-6.2-sol'
    assert _current_model({'model':'claude-opus-5-5'})['effort'] == 'xhigh'
    assert not servers.is_codex_job({'kind':'claude', 'args':{'model':'gemini-3', 'workspace':'W-002425'}})
