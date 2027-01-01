import test from 'node:test';
import assert from 'node:assert/strict';
import {dnsResolution} from './dnsResolution.mjs';

const cached={host:'example.test',recordType:'A',answer:'192.0.2.1',ttl:'60',elapsed:'40',cache:'present'};

test('reuses a valid cached address without upstream queries and preserves remaining TTL',()=>{
  const run=dnsResolution(cached);
  assert.equal(run.result,0);
  assert.equal(run.frames.some(frame=>frame.title==='Ask a root server'),false);
  assert.match(run.frames.find(frame=>frame.title==='Recursive resolver uses its cache').detail,/20 seconds of TTL remaining/);
  assert.match(run.frames.at(-1).detail,/separate HTTP connection/);
});

test('a cache miss performs root, TLD and authoritative stages before caching the answer',()=>{
  const run=dnsResolution({...cached,cache:'empty'});
  assert.equal(run.result,3);
  assert.deepEqual(run.frames.filter(frame=>['Ask a root server','Ask a TLD server','Ask the authoritative server'].includes(frame.title)).map(frame=>frame.title),[
    'Ask a root server','Ask a TLD server','Ask the authoritative server',
  ]);
  assert.equal(run.frames.at(-2).rows[0][1],'A 192.0.2.1 · expires after 60s');
});

test('a cache entry expires exactly at TTL and triggers fresh resolution',()=>{
  const run=dnsResolution({...cached,elapsed:'60'});
  assert.equal(run.result,3);
  assert.equal(run.frames.some(frame=>frame.title==='Cached record expires'),true);
});

test('A and AAAA records validate their corresponding address families',()=>{
  assert.equal(dnsResolution({...cached,recordType:'AAAA',answer:'2001:db8::1'}).result,0);
  assert.throws(()=>dnsResolution({...cached,recordType:'A',answer:'2001:db8::1'}),/valid IPv4/);
  assert.throws(()=>dnsResolution({...cached,recordType:'AAAA',answer:'192.0.2.1'}),/valid IPv6/);
  assert.throws(()=>dnsResolution({...cached,recordType:'AAAA',answer:'2001:::1'}),/valid IPv6/);
});

test('rejects invalid hostnames, cache state, TTL, and elapsed time',()=>{
  assert.throws(()=>dnsResolution({...cached,host:'bad..test'}),/hostname/);
  assert.throws(()=>dnsResolution({...cached,cache:'stale'}),/cache entry/);
  assert.throws(()=>dnsResolution({...cached,ttl:'-1'}),/TTL/);
  assert.throws(()=>dnsResolution({...cached,elapsed:'1.5'}),/Elapsed time/);
});
