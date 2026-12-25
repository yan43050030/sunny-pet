import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from services.agent.providers.endpoint import DEEPSEEK_URL, credential_name, normalize_base_url
from services.mvp.app import create_app
from services.mvp.models import Settings, Voice
from services.mvp.runtime import Runtime

LOCAL='http://127.0.0.1:11434/v1'
REMOTE='https://llm.example.com/v1'
SSE='data: {"model":"m","choices":[{"delta":{"role":"assistant","content":null,"tool_calls":null}}]}\n\n' \
    'data: {"choices":[{"delta":{"content":"你好"}}]}\n\ndata: {"choices":[],"usage":{}}\n\ndata: [DONE]\n\n'


class EndpointTests(unittest.TestCase):
    def test_addresses_are_normalized(self):
        for value, expected in {
            '':DEEPSEEK_URL,
            ' https://API.deepseek.com:443/ ':DEEPSEEK_URL,
            'https://llm.example.com/v1/chat/completions/':REMOTE,
            'http://127.0.0.1:11434/v1/':LOCAL,
            'http://localhost:1234/v1':'http://localhost:1234/v1',
            'http://192.168.1.9:8000':'http://192.168.1.9:8000',
            'http://[::1]:8000/v1':'http://[::1]:8000/v1',
            'http://nas.lan/v1':'http://nas.lan/v1',
        }.items():
            with self.subTest(value=value):
                self.assertEqual(normalize_base_url(value),expected)

    def test_unsafe_addresses_are_refused(self):
        for value in ('llm.example.com/v1','ftp://example.com','http://example.com/v1','http://8.8.8.8/v1','https://',
                      'https://user:secret@example.com','https://api.deepseek.com@example.com','https://example.com/v1?key=1',
                      'https://example.com/#a','https://exa mple.com','https://example.com:99999','https://api.deepseek.com\\@example.com'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                normalize_base_url(value)

    def test_only_the_exact_official_server_uses_the_deepseek_key(self):
        self.assertEqual(credential_name(DEEPSEEK_URL),'deepseek.api_key')
        self.assertEqual(credential_name(DEEPSEEK_URL+'/v1'),'deepseek.api_key')
        for value in ('https://api.deepseek.com.example.com','https://api.deepseek.com:8443','https://deepseek.com',REMOTE,LOCAL):
            self.assertNotEqual(credential_name(value),'deepseek.api_key')

    def test_voice_replies_are_off_by_default_and_old_settings_load(self):
        self.assertFalse(Voice().enabled)
        self.assertFalse(Voice().auto_start)
        old=Settings().model_dump()
        del old['llm_base_url']
        self.assertEqual(Settings.model_validate(old).llm_base_url,DEEPSEEK_URL)


class PackagedVoiceTests(unittest.TestCase):
    def test_a_packaged_voice_is_selected_but_stays_silent(self):
        identifier='7f6a0721aea91840c50dc021f6ca6392'
        with tempfile.TemporaryDirectory() as root:
            build=SimpleNamespace(root=Path(root))
            self.assertEqual(Runtime.packaged_voice(build),Voice())
            choice=Path(root,'resources/default-roles/voice.json')
            choice.parent.mkdir(parents=True)
            choice.write_text(json.dumps({'provider':'gpt_sovits','custom_id':identifier}),'utf-8')
            voice=Runtime.packaged_voice(build)
            self.assertEqual((voice.provider,voice.custom_id,voice.enabled,voice.auto_start),('gpt_sovits',identifier,False,False))
            for broken in ('[]','{}','{','{"provider":"other","custom_id":""}'):
                choice.write_text(broken,'utf-8')
                self.assertEqual(Runtime.packaged_voice(build),Voice())


class ProviderTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.store,self.requests={},[]
        self.reply=lambda request:httpx.Response(200,text=SSE,headers={'content-type':'text/event-stream'})
        real=httpx.AsyncClient
        def client(**options):
            def handle(request):
                self.requests.append(request)
                return self.reply(request)
            return real(transport=httpx.MockTransport(handle),**options)
        for target, value in (('services.agent.providers.deepseek.httpx.AsyncClient',client),
                              ('services.agent.providers.deepseek.credential_get',self.store.get),
                              ('services.mvp.app.credential_get',self.store.get),
                              ('services.mvp.app.credential_set',self.store.__setitem__)):
            patcher=patch(target,value)
            patcher.start()
            self.addCleanup(patcher.stop)
        environment=patch.dict('os.environ')
        environment.start()
        self.addCleanup(environment.stop)
        os.environ.pop('DEEPSEEK_API_KEY',None)
        app=create_app(data=temporary.name)
        self.runtime=app.state.runtime
        self.client=TestClient(app)
        self.client.__enter__()
        self.addCleanup(self.client.__exit__,None,None,None)
        self.client.get('/v1/session',headers={'X-Pet-Client':'desktop'})

    def use(self,address):
        settings=self.client.get('/v1/state').json()['settings']
        response=self.client.put('/v1/settings',json={**settings,'llm_base_url':address})
        self.assertEqual(response.status_code,200,response.text)
        return response.json()

    def optimize(self):
        return self.client.post('/v1/persona/optimize',json={'name':'Sunny','brief':'开朗'})

    def test_fresh_install_keeps_every_role_silent(self):
        roles=self.client.get('/v1/state').json()['roles']
        self.assertGreaterEqual(len(roles),1)
        for role in roles:
            self.assertFalse(role['voice']['enabled'])
            self.assertFalse(role['audio'])

    def test_deepseek_is_the_default_and_needs_a_key(self):
        state=self.client.get('/v1/state').json()
        self.assertEqual((state['llm_ready'],state['llm_custom']),(False,False))
        self.assertEqual(self.optimize().status_code,400)
        self.assertFalse(self.requests)
        self.client.put('/v1/api-key',json={'key':'official'})
        self.assertEqual(self.store,{'deepseek.api_key':'official'})
        self.assertEqual(self.optimize().status_code,200)
        request=self.requests[-1]
        self.assertEqual(str(request.url),'https://api.deepseek.com/chat/completions')
        self.assertEqual(request.headers['authorization'],'Bearer official')
        self.assertEqual(json.loads(request.content)['thinking'],{'type':'disabled'})

    def test_changing_the_address_never_sends_the_deepseek_key(self):
        self.store['deepseek.api_key']='official'
        os.environ['DEEPSEEK_API_KEY']='official-env'
        for address in (LOCAL,REMOTE):
            state=self.use(address)
            self.assertEqual((state['llm_ready'],state['llm_custom'],state['key_configured']),(True,True,False))
            response=self.optimize()
            self.assertEqual((response.status_code,response.json()['persona']),(200,'你好'))
            request=self.requests[-1]
            self.assertEqual(str(request.url),address+'/chat/completions')
            self.assertNotIn('authorization',request.headers)
            self.assertNotIn(b'official',request.content)
            self.assertNotIn('thinking',json.loads(request.content))

    def test_a_key_is_stored_for_the_address_it_was_typed_for(self):
        self.store['deepseek.api_key']='official'
        self.client.put('/v1/api-key',json={'key':'other','base_url':REMOTE})
        self.assertEqual(self.store,{'deepseek.api_key':'official','llm.api_key:https://llm.example.com':'other'})
        self.use(REMOTE)
        self.optimize()
        self.assertEqual(self.requests[-1].headers['authorization'],'Bearer other')
        self.use('')
        self.optimize()
        self.assertEqual(self.requests[-1].headers['authorization'],'Bearer official')

    def test_other_servers_are_not_asked_for_a_balance(self):
        self.store['deepseek.api_key']='official'
        self.use(REMOTE)
        self.assertFalse(self.client.get('/v1/deepseek/balance').json()['supported'])
        self.assertFalse(self.requests)

    def test_redirects_and_unreadable_replies_fail_cleanly(self):
        self.client.put('/v1/api-key',json={'key':'other','base_url':REMOTE})
        self.use(REMOTE)
        self.reply=lambda request:httpx.Response(307,headers={'location':'https://elsewhere.example.net/'})
        self.assertEqual(self.optimize().status_code,400)
        self.assertEqual({request.url.host for request in self.requests},{'llm.example.com'})
        self.reply=lambda request:httpx.Response(200,text='data: <html>\n\n')
        self.assertEqual(self.optimize().status_code,400)

    def test_bad_addresses_are_rejected_and_reset_restores_the_defaults(self):
        settings=self.client.get('/v1/state').json()['settings']
        self.assertEqual(self.client.put('/v1/settings',json={**settings,'llm_base_url':'http://example.com/v1'}).status_code,422)
        self.use(LOCAL)
        role=self.runtime.role('default')
        role.voice.enabled=True
        self.runtime.set_roles([role])
        self.assertEqual(self.client.post('/v1/settings/reset').status_code,200)
        state=self.client.get('/v1/state').json()
        self.assertEqual((state['settings']['llm_base_url'],state['llm_custom']),(DEEPSEEK_URL,False))
        self.assertFalse(any(role['voice']['enabled'] for role in state['roles']))


if __name__=='__main__':
    unittest.main()
