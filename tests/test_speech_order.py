import asyncio
import io
import tempfile
import unittest
from unittest.mock import patch
import wave

from services.agent.voice.tts import AudioResult
from services.mvp.app import create_app
from services.mvp.models import Voice
from services.mvp.speech_text import LONGEST, pieces


def sound():
    data=io.BytesIO()
    with wave.open(data,'wb') as audio:
        audio.setparams((1,2,16000,0,'NONE',''))
        audio.writeframes(bytes(3200))
    return AudioResult(data.getvalue(),'fixture')


class PieceTests(unittest.TestCase):
    def test_sentences_stay_whole_and_nothing_is_lost(self):
        text='你好呀，今天过得怎么样？我刚刚整理了一下桌面。要不要休息一会儿？'
        self.assertEqual(pieces(text),['你好呀，今天过得怎么样？','我刚刚整理了一下桌面。','要不要休息一会儿？'])
        long='今天的安排有点多，'*20+'慢慢来。'
        self.assertEqual(''.join(pieces(long)),long)
        self.assertTrue(all(len(part)<=LONGEST for part in pieces(long)))
        self.assertEqual(len(pieces('字'*100)),3)
        self.assertEqual(pieces('好。那我们开始吧，先看第一件事。'),['好。那我们开始吧，先看第一件事。'])
        self.assertEqual(pieces('……！'),[])
        self.assertEqual(pieces('  '),[])
        self.assertEqual(pieces('他说：“走吧！”然后就走了。'),['他说：“走吧！”然后就走了。'])


class SpeechOrderTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.runtime=create_app(data=temporary.name).state.runtime
        self.events=[]
        async def emit(kind,payload):
            self.events.append((kind,payload.get('phase') or payload.get('text') or ''))
            if kind=='audio':
                playback=self.runtime.playback
                asyncio.get_running_loop().call_soon(lambda:playback[3].done() or playback[3].set_result(True))
        async def pause(seconds):
            self.events.append(('wait',seconds))
        self.runtime.emit=emit
        self.pause=pause

    def use(self,**voice):
        role=self.runtime.role('default')
        role.voice=Voice(provider='gpt_sovits',**voice)
        self.runtime.set_roles([role])

    async def speak(self,text,speech,**options):
        self.runtime.speech=speech
        with patch('services.mvp.runtime.asyncio.sleep',self.pause):
            await self.runtime.speak('default',text,**options)

    async def test_silent_mode_never_asks_for_a_voice(self):
        self.use()
        async def speech(*_):
            self.fail('no voice may be used')
        await self.speak('你好呀，今天怎么样？',speech)
        self.assertEqual(self.events,[('frame','speaking'),('wait',self.runtime.settings().bubble_seconds),('frame','idle')])

    async def test_text_comes_first_and_sentences_are_prepared_ahead(self):
        self.use(enabled=True)
        made=[]
        async def speech(role,part):
            self.assertIn(('frame','speaking'),self.events)
            made.append(part)
            return sound()
        await self.speak('今天天气真的很好呀。我们出去走一走吧。',speech)
        self.assertEqual(made,['今天天气真的很好呀。','我们出去走一走吧。'])
        self.assertEqual([kind for kind,_ in self.events],['frame','audio','audio','wait','frame'])
        self.assertEqual(self.events[-2],('wait',1))

    async def test_failed_or_missing_voice_keeps_the_text_visible(self):
        self.use(enabled=True)
        for error in (ValueError('没有找到这个音色的文件，请先完成音色安装。'),RuntimeError('boom')):
            self.events.clear()
            async def speech(*_):
                raise error
            await self.speak('今天天气真的很好呀。我们出去走一走吧。',speech)
            self.assertEqual([kind for kind,_ in self.events],['frame','notice','wait','frame'])
            self.assertEqual(self.events[2],('wait',self.runtime.settings().bubble_seconds))
            self.assertNotIn('boom',self.events[1][1])

    async def test_failure_after_the_first_sentence_reports_once(self):
        self.use(enabled=True)
        answers=[sound(),ValueError('坏了')]
        async def speech(*_):
            value=answers.pop(0)
            if isinstance(value,Exception):
                raise value
            return value
        await self.speak('今天天气真的很好呀。我们出去走一走吧。然后再回来吃饭吧。',speech)
        self.assertEqual([kind for kind,_ in self.events],['frame','audio','notice','wait','frame'])

    async def test_stopping_while_the_voice_is_slow_cancels_it(self):
        self.use(enabled=True)
        started,cancelled=asyncio.Event(),asyncio.Event()
        async def speech(*_):
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                cancelled.set()
        self.runtime.speech=speech
        await self.runtime.start(lambda:self.runtime.speak('default','今天天气真的很好呀。'))
        await asyncio.wait_for(started.wait(),2)
        self.assertEqual(self.runtime.frames['default']['text'],'今天天气真的很好呀。')
        await self.runtime.stop()
        self.assertTrue(cancelled.is_set())
        self.assertIsNone(self.runtime.run_id)


if __name__=='__main__':
    unittest.main()
