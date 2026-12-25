import {renderToStaticMarkup} from 'react-dom/server';
import {expect,it} from 'vitest';
import {Preferences} from './Panels';
import type {Snapshot} from './types';

function page(change:Partial<Snapshot>,address='https://api.deepseek.com') {
  const state={roles:[],frames:{},run_id:null,active_role:null,paused:false,asr_installed:false,asr_history:[],notices:[],
    key_configured:false,llm_ready:false,llm_custom:false,auto_memory:true,
    settings:{model:'deepseek-flash',llm_base_url:address,asr_hotwords:[],silence_seconds:.8,threshold:.015,continuous_seconds:60,
      bubble_seconds:20,appearance:{mode:'light',dark_from:'19:00',dark_until:'07:00'}},...change} as Snapshot;
  return renderToStaticMarkup(<Preferences state={state} report={()=>{}}/>);
}

it('shows the model address, with DeepSeek and its balance by default',()=>{
  const html=page({});
  expect(html).toContain('模型地址');
  expect(html).toContain('value="https://api.deepseek.com"');
  expect(html).toContain('DeepSeek API 余额');
  expect(html).toContain('placeholder="输入密钥"');
});

it('hides the DeepSeek balance and allows an empty key for another server',()=>{
  const html=page({llm_custom:true,llm_ready:true},'http://127.0.0.1:11434/v1');
  expect(html).toContain('value="http://127.0.0.1:11434/v1"');
  expect(html).not.toContain('DeepSeek API 余额');
  expect(html).toContain('placeholder="可留空"');
});
