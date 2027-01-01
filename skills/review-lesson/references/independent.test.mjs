import test from 'node:test';
import assert from 'node:assert/strict';
import { prepareReaderJobs, reviewIndependent } from './independent.mjs';

const lesson = {
  id: 'area', revision: 1, language: 'English', objective: 'Compare rectangle areas.',
  prior: 'Count and multiply.', text: 'Multiply the two side lengths in the same units.',
  figure: 'A three by two grid.', questions: ['Find the area of a 5 by 7 grid.', 'What if one side is zero?']
};
const roles = ['beginner', 'intermediate', 'advanced'];

// Simulated host receipts only. No reader or factual verification is performed here.
function fixture() {
  const calls = [];
  let counter = 0;
  return {
    calls,
    host: {
      authorSessionId: 'author',
      preflight(p, { runId }) {
        calls.push('preflight');
        return { runId, safeToShare: true, unseen: true };
      },
      openSession(role) {
        calls.push('open:' + role);
        return { sessionId: 's' + ++counter, isolated: true, fresh: true };
      },
      runReader({ role, user }, { sessionId, runId }) {
        calls.push('read:' + role);
        const { id, revision } = JSON.parse(user);
        return { sessionId, runId, report: {
          id, revision, role, understood: 'Test teach-back by ' + role, answer: '35 squares',
          boundary: 'Zero area.', gap: 'None.', edit: 'None.', verdict: 'READY'
        } };
      }
    },
    verify(p, reports, { runId }) {
      calls.push('verify');
      return { runId, verifierSessionId: 'checker', verified: true, answersChecked: true, blocker: false, evidence: 'Mock evidence.' };
    }
  };
}

test('same student material, separate duties, no inherited, private or custom-serialized fields', () => {
  const questions = [...lesson.questions];
  questions.note = 'hidden';
  questions.toJSON = () => ['hidden'];
  const draft = { ...lesson, questions, author: 'hidden', key: 'hidden', history: ['hidden'], toJSON: () => 'hidden' };
  Object.defineProperty(draft, 'reports', { get() { throw new Error('Never read me'); } });
  const jobs = prepareReaderJobs(draft);
  assert.deepEqual(jobs.map(j => j.role), roles);
  assert.equal(new Set(jobs.map(j => j.user)).size, 1);
  assert.deepEqual(JSON.parse(jobs[0].user), lesson);
  assert.doesNotMatch(JSON.stringify(jobs), /hidden/);
  assert.match(jobs[0].system, /first unexplained dependency.*return to/);
  assert.match(jobs[1].system, /fresh transfer.*plausible mistake/);
  assert.match(jobs[2].system, /scope.*evidence.*counterexample/);
});

test('invalid or copied probes, non-strings, accessors and unsafe budgets fail before release', async () => {
  const f = fixture();
  for (const [message, ...patches] of [
    [/^Invalid draft$/, { prior: ['history'] }, { figure: { key: 'answer' } }, { text: null }, { id: ' ' },
      { language: 1 }, { revision: 0 }, { questions: ['one'] }, { questions: ['a', 'b', 'c'] }],
    [/^missing field 0$/, { questions: [, 'two'] }],
    [/^Invalid probes$/, { questions: ['a', {}] }],
    [/^Use distinct unseen probes$/, { questions: ['one?', ' ONE '] }, { questions: ['one.', 'One!'] },
      { questions: ['a THREE by two grid?', 'a new task'] }, { questions: [lesson.text, 'a new task'] }]
  ]) for (const patch of patches) {
    await assert.rejects(reviewIndependent({ ...lesson, ...patch }, f), { name: 'TypeError', message });
  }
  const accessor = Object.defineProperty({ ...lesson }, 'text', { get() { throw Error('Do not invoke'); } });
  assert.throws(() => prepareReaderJobs(accessor), { name: 'TypeError', message: 'missing field text' });
  assert.throws(() => prepareReaderJobs(Object.create(lesson)), { name: 'TypeError', message: 'Expected a plain draft' });
  for (const timeoutMs of [0, 0.5, 600001, Infinity]) {
    await assert.rejects(reviewIndependent(lesson, { ...f, timeoutMs }), { name: 'RangeError', message: 'Invalid timeoutMs' });
  }
  assert.deepEqual(f.calls, []);
});

test('a mode flag alone cannot start an independent review', async () => {
  const r = await reviewIndependent(lesson, { isolated: true, mode: 'separate' });
  assert.equal(r.status, 'REVIEW_PENDING');
  assert.deepEqual(r.history[0].missing, roles);
  assert.deepEqual(r.history[0].reports, []);
});

test('preflight must clear the actual packet, release safety and novelty', async () => {
  for (const change of [{ runId: 'old' }, { safeToShare: false }, { unseen: 'yes' }]) {
    const f = fixture();
    const prior = f.host.preflight;
    f.host.preflight = (...args) => ({ ...prior(...args), ...change });
    assert.equal((await reviewIndependent(lesson, f)).status, 'REVIEW_PENDING');
    assert.deepEqual(f.calls, ['preflight']);
  }
});

test('all distinct fresh sessions must be reserved before any dispatch', async () => {
  for (const change of [{ sessionId: 'author' }, { sessionId: 'shared' }, { fresh: false }, { isolated: 1 }]) {
    const f = fixture();
    const prior = f.host.openSession;
    f.host.openSession = (...args) => ({ ...prior(...args), ...change });
    const r = await reviewIndependent(lesson, f);
    assert.equal(r.status, 'REVIEW_PENDING');
    assert.deepEqual(r.history[0].missing, roles);
    assert.ok(f.calls.every(c => !c.startsWith('read:')));
  }
});

test('all reports arrive before verification, host mutations cannot change frozen data', async () => {
  const f = fixture();
  const { runReader, preflight } = f.host;
  const verify = f.verify;
  let completed = 0;
  f.host.preflight = (p, ctx) => { p.text = 'changed'; return preflight(p, ctx); };
  f.host.runReader = async (job, ctx) => {
    assert.deepEqual(JSON.parse(job.user), lesson);
    if (job.role === 'beginner') await new Promise(resolve => setTimeout(resolve, 10));
    completed++;
    return runReader(job, ctx);
  };
  f.verify = (p, reports, ctx) => {
    assert.equal(completed, 3);
    assert.deepEqual(reports.map(r => r.role), roles);
    p.questions.pop();
    reports[0].verdict = 'REVISE';
    return verify(p, reports, ctx);
  };
  const r = await reviewIndependent({ ...lesson, key: 'private' }, f);
  assert.equal(r.status, 'EDITORIAL_READY');
  assert.deepEqual(r.draft, lesson);
  assert.equal(r.history[0].reports[0].verdict, 'READY');
  assert.equal(f.calls.at(-1), 'verify');
});

test('reject stale, misbound, malformed or failed reports without passing them to the editor', async () => {
  for (const update of [
    r => { r.runId = 'old'; }, r => { r.sessionId = 'other'; }, r => { r.report.id = 'other'; },
    r => { r.report.revision++; }, r => { r.report.role = 'advanced'; }, r => { r.report.answer = ' '; },
    r => { r.report.verified = true; }, r => { r.report.verdict = 'PASS'; }, r => { r.report.edit = {}; },
    r => { r.failed = true; }, () => { throw new Error('private error'); }
  ]) {
    const f = fixture();
    const prior = f.host.runReader;
    f.host.runReader = (...args) => {
      const reply = prior(...args);
      if (reply.report.role === 'beginner') update(reply);
      return reply;
    };
    const r = await reviewIndependent(lesson, f);
    assert.equal(r.status, 'REVIEW_PENDING');
    assert.deepEqual(r.history[0].missing, ['beginner']);
    assert.equal(r.history[0].reports.length, 2);
    assert.ok(!f.calls.includes('verify'));
    assert.doesNotMatch(JSON.stringify(r), /private error/);
  }
});

test('relabeling the same observations does not create independent evidence', async () => {
  const f = fixture();
  const prior = f.host.runReader;
  f.host.runReader = (...args) => {
    const r = prior(...args);
    r.report.understood = 'Copy';
    return r;
  };
  const r = await reviewIndependent(lesson, f);
  assert.equal(r.status, 'REVIEW_PENDING');
  assert.ok(r.history[0].sessions.every(s => s.state === 'duplicate'));
});

test('a complete, current, affirmative editor check is mandatory', async () => {
  for (const change of [null, { runId: 'old' }, { verified: false }, { blocker: 'false' },
    { evidence: ' ' }, { answersChecked: false }, { unresolved: true }]) {
    const f = fixture();
    const prior = f.verify;
    f.verify = change && ((...a) => ({ ...prior(...a), ...change }));
    assert.equal((await reviewIndependent(lesson, f)).status, 'VERIFICATION_PENDING');
  }
});

test('reader dissent survives a favorable check and a missing check', async () => {
  for (const checked of [true, false]) {
    const f = fixture();
    const prior = f.host.runReader;
    f.host.runReader = (...a) => {
      const r = prior(...a);
      if (r.report.role === 'advanced') r.report.verdict = 'REVISE';
      return r;
    };
    if (!checked) delete f.verify;
    assert.equal((await reviewIndependent(lesson, f)).reason, 'reader_objection');
  }
});

function blocked() {
  const f = fixture();
  const prior = f.verify;
  f.verify = (...a) => ({ ...prior(...a), blocker: true });
  f.revise = p => ({ ...p, text: p.text + ' Count again.', revision: p.revision + 1,
    questions: ['Count squares in a 4 by ' + (p.revision + 3) + ' rectangle.', 'Can area be ' + p.revision + ' with a missing side length?'] });
  return f;
}

test('a blocker cannot be voted away, two repairs maximum with fresh sessions and archived drafts', async () => {
  const r = await reviewIndependent(lesson, blocked());
  assert.equal(r.status, 'EDITOR_REQUIRED');
  assert.deepEqual(r.history.map(h => h.revision), [1, 2, 3]);
  assert.deepEqual(r.history[0].packet, lesson);
  assert.equal(new Set(r.history.flatMap(h => h.sessions.map(s => s.sessionId))).size, 9);
  assert.equal(new Set(r.history.map(h => h.runId)).size, 3);
});

test('reject revision drift, unchanged packets, and reused sessions on retry', async () => {
  for (const patch of [{ id: 'other' }, { revision: 3 }, { text: lesson.text, key: 'new' }]) {
    const f = blocked();
    const prior = f.revise;
    f.revise = p => ({ ...prior(p), ...patch });
    const r = await reviewIndependent(lesson, f);
    assert.equal(r.reason, 'invalid_revision');
    assert.equal(r.history.length, 1);
  }
  const f = blocked();
  f.host.openSession = role => ({ sessionId: role, isolated: true, fresh: true });
  const r = await reviewIndependent(lesson, f);
  assert.equal(r.status, 'REVIEW_PENDING');
  assert.ok(r.history[1].sessions.every(s => s.state === 'reused_session'));
});

test('a hung callback at any stage is aborted and cannot grant approval', async t => {
  // Mock time moves only once the hung callback is waiting, so a slow machine cannot time out an earlier stage.
  t.mock.timers.enable({ apis: ['setTimeout'] });
  for (const phase of ['preflight', 'openSession', 'runReader', 'verify', 'revise']) {
    const f = blocked();
    let aborted = false;
    const target = phase in f.host ? f.host : f;
    target[phase] = (...args) => new Promise(() => {
      args.at(-1).signal.addEventListener('abort', () => { aborted = true; });
      queueMicrotask(() => t.mock.timers.tick(600000));
    });
    const r = await reviewIndependent(lesson, { ...f, timeoutMs: 600000 });
    assert.ok(aborted, phase);
    assert.equal(r.status, phase === 'verify' ? 'VERIFICATION_PENDING' : phase === 'revise' ? 'REVISE' : 'REVIEW_PENDING');
  }
});

test('a reader or author cannot sign off as verifier', async () => {
  for (const verifierSessionId of ['author','s1','s3','',undefined]) {
    const f=fixture(), verify=f.verify;
    f.verify=(...a)=>({...verify(...a), verifierSessionId});
    assert.equal((await reviewIndependent(lesson,f)).status,'VERIFICATION_PENDING');
  }
});
test('fresh contexts cannot reuse a prior probe even in the other position', async () => {
  const f=blocked(), revise=f.revise;
  f.revise=p=>p.revision===1?revise(p):{...revise(p),questions:['What shape is this?', lesson.questions[0].toUpperCase()]};
  const result=await reviewIndependent(lesson,f);
  assert.equal(result.history.length,2);
  assert.equal(result.reason,'invalid_revision');
});
