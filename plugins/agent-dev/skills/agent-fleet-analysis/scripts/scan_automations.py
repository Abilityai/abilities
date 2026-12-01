#!/usr/bin/env python3
"""
Agent Fleet Analysis — deterministic automation scan.

Reads what can be read from files, the same way every time, so the verdicts in
the report cite evidence instead of impressions:

  * n8n workflow exports — every JSON file under the scan paths (no file cap),
    including one-file exports that hold many workflows.
  * a described inventory (CSV / JSON / YAML) for tools that have no bulk
    export (Zapier, Make, anything a person can list).

For each automation it emits the signals it found and a suggested verdict —
keep / wrap / rebuild — with a reason, a confidence and the questions the files
cannot answer. The skill reviews the suggestion; it does not have to accept it.

Usage:
    python3 scan_automations.py PATH [PATH ...] [--inventory FILE] --out scan.json
    python3 scan_automations.py --inventory zaps.csv --out scan.json

Standard library only.
"""

import argparse
import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

PRUNE_DIRS = {
    'node_modules', '.git', '.venv', 'venv', 'env', '__pycache__', 'site-packages',
    'dist', 'build', '.next', '.cache', 'postgres-data', 'pgdata', '.idea',
    '.vscode', '.cursor', 'vendor', 'target', '.terraform', 'coverage',
    '_sources', 'pending-skills', '_rescore',
}
MAX_BYTES = 25 * 1024 * 1024
HIGH_VOLUME_RUNS_PER_DAY = 96          # every 15 minutes or more often

# ── n8n node vocabulary ───────────────────────────────────────────────────────
SCHEDULE_TRIGGERS = {'scheduleTrigger', 'cron', 'interval'}
WEBHOOK_TRIGGERS = {'webhook'}
NON_SUFFIX_TRIGGERS = {'webhook', 'cron', 'interval', 'start', 'emailReadImap'}
FREE_TEXT_TRIGGERS = {
    'gmailTrigger', 'emailReadImap', 'telegramTrigger', 'slackTrigger', 'chatTrigger',
    'formTrigger', 'whatsAppTrigger', 'discordTrigger', 'microsoftOutlookTrigger',
    'mattermostTrigger', 'typeformTrigger', 'jotFormTrigger', 'microsoftTeamsTrigger',
    'intercomTrigger', 'zendeskTrigger', 'helpScoutTrigger',
}
BRANCH_NODES = {'if', 'switch', 'filter'}
CODE_NODES = {'code', 'function', 'functionItem', 'executeCommand'}
PLUMBING = {'stickyNote', 'noOp', 'set', 'merge', 'splitInBatches', 'itemLists',
            'splitOut', 'aggregate', 'limit', 'sort', 'removeDuplicates',
            'dateTime', 'editFields', 'renameKeys', 'summarize'}

LLM_BASE_NODES = {'openAi', 'mistralAi', 'perplexity', 'anthropic', 'googleGemini',
                  'cohere', 'huggingFaceInference', 'deepL_ai'}
LLM_HOSTS = ('api.openai.com', 'anthropic.com', 'generativelanguage.googleapis.com',
             'openrouter.ai', 'api.mistral.ai', 'api.groq.com', 'api.cohere',
             'api.perplexity.ai', 'aiplatform.googleapis.com', 'api.together',
             'openai.azure.com', 'api.deepseek.com', 'api.x.ai', 'localhost:11434')
LLM_NAME_HINT = re.compile(r'(openai|claude|anthropic|gemini|gpt|llm|ollama|mistral|groq)', re.I)

# high-cost writes: a mistake reaches a customer, a record of truth or money
COSTLY = {
    'email': {'gmail', 'emailSend', 'sendGrid', 'mailgun', 'mailchimp', 'mailjet',
              'microsoftOutlook', 'awsSes', 'sendInBlue', 'brevo', 'activeCampaign',
              'lemlist', 'convertKit', 'customerIo', 'postmark', 'mandrill'},
    'CRM': {'hubspot', 'salesforce', 'pipedrive', 'zohoCrm', 'copper', 'freshworksCrm',
            'highLevel', 'keap', 'agileCrm', 'intercom', 'zendesk', 'freshdesk',
            'marketo', 'pardot', 'close'},
    'payments': {'stripe', 'payPal', 'quickbooks', 'xero', 'chargebee', 'shopify',
                 'wooCommerce', 'paddle', 'wise'},
    'public posts': {'twitter', 'linkedIn', 'facebookGraphApi', 'wordpress', 'medium',
                     'youTube', 'reddit', 'webflow', 'ghost'},
    'SMS / phone': {'twilio', 'whatsApp', 'vonage', 'messageBird', 'plivo'},
}
NOTIFY = {'slack', 'telegram', 'discord', 'mattermost', 'microsoftTeams', 'pushover',
          'pushbullet', 'matrix', 'rocketchat', 'googleChat'}
STORES = {'googleSheets', 'postgres', 'mySql', 'mongoDb', 'redis', 'airtable', 'notion',
          'supabase', 'baserow', 'nocoDb', 'microsoftSql', 'dataTable', 'microsoftExcel',
          'snowflake', 'googleBigQuery', 'sqlite', 'crateDb', 'questDb', 'timescaleDb'}
READ_OPS = {'get', 'getAll', 'getMany', 'search', 'read', 'lookup', 'select', 'list',
            'download', 'find', 'aggregate', 'count', 'getRows', 'readRows', 'query'}
SQL_WRITE = re.compile(r'\b(insert|update|delete|upsert|merge|truncate|drop)\b', re.I)

PRETTY = {
    'httpRequest': 'HTTP Request', 'scheduleTrigger': 'Schedule', 'cron': 'Cron',
    'if': 'IF', 'googleSheets': 'Google Sheets', 'openAi': 'OpenAI', 'mySql': 'MySQL',
    'lmChatOpenAi': 'OpenAI chat model', 'lmChatAnthropic': 'Anthropic chat model',
    'agent': 'AI Agent', 'chainLlm': 'LLM chain', 'emailSend': 'Send Email',
    'executeWorkflow': 'Execute Workflow', 'hubspot': 'HubSpot', 'linkedIn': 'LinkedIn',
    'noOp': 'No-op', 'set': 'Set', 'code': 'Code', 'webhook': 'Webhook',
    'respondToWebhook': 'Respond to Webhook', 'splitInBatches': 'Loop',
    'facebookGraphApi': 'Facebook', 'youTube': 'YouTube', 'payPal': 'PayPal',
    'wooCommerce': 'WooCommerce', 'zohoCrm': 'Zoho CRM', 'nocoDb': 'NocoDB',
    'mongoDb': 'MongoDB', 'awsSes': 'Amazon SES', 'sendGrid': 'SendGrid',
    'whatsApp': 'WhatsApp', 'microsoftOutlook': 'Outlook', 'microsoftTeams': 'Teams',
    'googleBigQuery': 'BigQuery', 'dataTable': 'n8n data table',
    'emailReadImap': 'Email inbox', 'chat': 'Chat', 'mcp': 'MCP', 'openAi ': 'OpenAI',
    'OpenAi': 'OpenAI', 'googleGemini': 'Google Gemini', 'gmail': 'Gmail',
    'github': 'GitHub', 'toolWorkflow': 'Workflow used as a tool',
    'chainLlm': 'LLM chain', 'outputParserStructured': 'Structured output parser',
}


def short(node_type):
    return (node_type or '').split('.')[-1]


def pretty(s):
    if s in PRETTY:
        return PRETTY[s]
    base = s[:-7] if s.endswith('Trigger') and len(s) > 7 else s
    if base in PRETTY:
        return PRETTY[base]
    if base.startswith('lmChat') and len(base) > 6:
        return pretty(base[6:]) + ' chat model'
    words = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', base)
    return words[:1].upper() + words[1:]


def join_words(items, limit=4):
    items = list(items)
    extra = len(items) - limit
    head = items[:limit]
    if extra > 0:
        return ', '.join(head) + f' and {extra} more'
    if len(head) > 1:
        return ', '.join(head[:-1]) + ' and ' + head[-1]
    return head[0] if head else ''


# ── schedule → runs per day ───────────────────────────────────────────────────
def cron_runs_per_day(expr):
    parts = (expr or '').split()
    if len(parts) == 6:          # n8n allows a leading seconds field
        parts = parts[1:]
    if len(parts) != 5:
        return None

    def count(field, span):
        total = 0
        for piece in field.split(','):
            if piece == '*':
                total += span
            elif piece.startswith('*/'):
                try:
                    total += max(1, span // int(piece[2:]))
                except ValueError:
                    return None
            elif '-' in piece:
                rng, _, step = piece.partition('/')
                try:
                    a, b = rng.split('-')
                    n = int(b) - int(a) + 1
                    total += max(1, n // int(step)) if step else n
                except ValueError:
                    return None
            else:
                total += 1
        return total

    minutes, hours = count(parts[0], 60), count(parts[1], 24)
    if minutes is None or hours is None:
        return None
    per_day = minutes * hours
    if parts[2] != '*' and parts[4] == '*':      # some days of the month
        per_day = per_day * max(1, len(parts[2].split(','))) / 30.0
    elif parts[4] not in ('*', '?'):             # some days of the week
        days = count(parts[4], 7) or 7
        per_day = per_day * min(days, 7) / 7.0
    return per_day


def schedule_runs_per_day(node):
    """Best estimate of runs per day for one schedule node, or None."""
    p = node.get('parameters') or {}
    t = short(node.get('type'))
    best = None

    def take(v):
        nonlocal best
        if v is not None and (best is None or v > best):
            best = v

    try:
        if t == 'scheduleTrigger':
            for it in ((p.get('rule') or {}).get('interval') or [{}]):
                field = it.get('field', 'days')
                if field == 'seconds':
                    take(86400 / max(1, int(it.get('secondsInterval', 30))))
                elif field == 'minutes':
                    take(1440 / max(1, int(it.get('minutesInterval', 5))))
                elif field == 'hours':
                    take(24 / max(1, int(it.get('hoursInterval', 1))))
                elif field == 'days':
                    take(1 / max(1, int(it.get('daysInterval', 1))))
                elif field == 'weeks':
                    days = it.get('triggerAtDay') or [1]
                    take(len(days) / (7.0 * max(1, int(it.get('weeksInterval', 1)))))
                elif field == 'months':
                    take(1 / 30.0)
                elif field == 'cronExpression':
                    take(cron_runs_per_day(it.get('expression')))
        elif t == 'cron':
            for it in ((p.get('triggerTimes') or {}).get('item') or [{}]):
                mode = it.get('mode', 'everyDay')
                if mode == 'everyMinute':
                    take(1440)
                elif mode == 'everyHour':
                    take(24)
                elif mode == 'everyX':
                    v = max(1, int(it.get('value', 2)))
                    take(1440 / v if it.get('unit', 'hours') == 'minutes' else 24 / v)
                elif mode == 'everyDay':
                    take(1)
                elif mode == 'everyWeek':
                    take(1 / 7.0)
                elif mode == 'everyMonth':
                    take(1 / 30.0)
                elif mode == 'custom':
                    take(cron_runs_per_day(it.get('cronExpression')))
        elif t == 'interval':
            v = max(1, int(p.get('interval', 1)))
            unit = p.get('unit', 'seconds')
            take({'seconds': 86400, 'minutes': 1440, 'hours': 24}.get(unit, 24) / v)
    except (TypeError, ValueError, AttributeError):
        return best
    return best


def runs_phrase(per_day):
    if per_day is None:
        return 'on a schedule (frequency not readable)'
    if per_day >= 1440:
        return 'every minute or faster'
    if per_day >= 24:
        mins = round(1440 / per_day)
        return f'about every {mins} min ({round(per_day)} runs a day)'
    if per_day >= 1.5:
        return f'about {round(per_day)} times a day'
    if per_day >= 0.9:
        return 'once a day'
    if per_day >= 0.12:
        return f'about {max(1, round(per_day * 7))} times a week'
    return 'about once a month'


# ── one n8n workflow → signals ────────────────────────────────────────────────
def is_workflow(obj):
    return (isinstance(obj, dict) and isinstance(obj.get('nodes'), list)
            and isinstance(obj.get('connections'), dict))


def find_workflows(obj, depth=0):
    """Yield every workflow object inside a parsed JSON value."""
    if is_workflow(obj):
        yield obj
        return
    if depth > 3:
        return
    if isinstance(obj, list):
        for item in obj:
            yield from find_workflows(item, depth + 1)
    elif isinstance(obj, dict):
        for key in ('workflows', 'data', 'items', 'workflow'):
            if key in obj:
                yield from find_workflows(obj[key], depth + 1)


def is_write(node, kind):
    p = node.get('parameters') or {}
    op = p.get('operation')
    if isinstance(op, str):
        if op in READ_OPS or op.startswith('get') or op.startswith('search'):
            return False
        if op == 'executeQuery':
            return bool(SQL_WRITE.search(str(p.get('query', ''))))
        return True
    # no operation recorded = the node's default; sending nodes default to send
    return kind in ('email', 'SMS / phone', 'public posts', 'CRM', 'payments')


def analyse_workflow(wf, file_path, index_in_file, total_in_file):
    nodes = [n for n in wf.get('nodes', []) if isinstance(n, dict)]
    live = [n for n in nodes if not n.get('disabled') and short(n.get('type')) != 'stickyNote']
    types = [short(n.get('type')) for n in live]
    full_types = [n.get('type') or '' for n in live]
    counts = Counter(types)

    # triggers
    triggers, runs_per_day, free_text = [], None, []
    for n in live:
        t = short(n.get('type'))
        if not (t.endswith('Trigger') or t in NON_SUFFIX_TRIGGERS):
            continue
        if t in SCHEDULE_TRIGGERS:
            triggers.append('schedule')
            r = schedule_runs_per_day(n)
            if r is not None and (runs_per_day is None or r > runs_per_day):
                runs_per_day = r
        elif t in WEBHOOK_TRIGGERS:
            triggers.append('webhook')
        elif t == 'manualTrigger' or t == 'start':
            triggers.append('manual')
        elif t == 'executeWorkflowTrigger':
            triggers.append('called by another workflow')
        elif t == 'errorTrigger':
            triggers.append('error handler')
        else:
            triggers.append(f'{pretty(t)} event')
        if t in FREE_TEXT_TRIGGERS:
            free_text.append(pretty(t))
    triggers = list(dict.fromkeys(triggers))

    # AI steps
    agents = chains = models = memory = tools = vectors = http_llm = 0
    prompts = []
    for n, t, ft in zip(live, types, full_types):
        p = n.get('parameters') or {}
        lang = 'langchain' in ft
        if lang:
            if t in ('agent', 'openAiAssistant') or t.startswith('agent'):
                agents += 1
            elif t.startswith('lm') or t.startswith('embeddings'):
                models += 1
            elif t.startswith('memory'):
                memory += 1
            elif t.startswith('tool') or t.startswith('mcp'):
                tools += 1
            elif t.startswith('vectorStore') or t.startswith('retriever') or t.startswith('document'):
                vectors += 1
            elif t.startswith('chain') or t in ('openAi', 'informationExtractor', 'textClassifier',
                                                'sentimentAnalysis', 'googleGemini', 'anthropic'):
                chains += 1
        elif t in LLM_BASE_NODES:
            chains += 1
        elif t == 'httpRequest' and any(h in str(p.get('url', '')) for h in LLM_HOSTS):
            http_llm += 1
        elif '.' in ft and not ft.startswith('n8n-nodes-base') and LLM_NAME_HINT.search(ft):
            chains += 1
        for key in ('systemMessage', 'prompt', 'text', 'messages'):
            for holder in (p, p.get('options') or {}):
                v = holder.get(key) if isinstance(holder, dict) else None
                if (lang or t in LLM_BASE_NODES) and v:
                    s = v if isinstance(v, str) else json.dumps(v)
                    if len(s) > 40:
                        prompts.append(s)
    llm_calls = agents + chains + http_llm
    if llm_calls == 0 and models:
        llm_calls = models
    has_ai = llm_calls > 0

    # decisions
    branches = 0
    for n, t in zip(live, types):
        if t in ('if', 'filter'):
            branches += 1
        elif t == 'switch':
            p = n.get('parameters') or {}
            rules = (p.get('rules') or {})
            vals = rules.get('values') or rules.get('rules') or []
            branches += max(2, len(vals)) if isinstance(vals, list) else 2

    # writes, state, people
    costly, notify, store_reads, store_writes, http_writes = {}, set(), set(), set(), 0
    for n, t in zip(live, types):
        base = t[:-4] if t.endswith('Tool') and len(t) > 4 else t
        p = n.get('parameters') or {}
        for kind, members in COSTLY.items():
            if base in members and is_write(n, kind):
                costly.setdefault(kind, set()).add(pretty(base))
        if base in NOTIFY and is_write(n, 'notify'):
            notify.add(pretty(base))
        if base in STORES:
            (store_writes if is_write(n, 'store') else store_reads).add(pretty(base))
        if t == 'httpRequest' and str(p.get('method', 'GET')).upper() in ('POST', 'PUT', 'PATCH', 'DELETE') \
                and not any(h in str(p.get('url', '')) for h in LLM_HOSTS):
            http_writes += 1
    raw = json.dumps(wf.get('nodes', []))
    static_state = 'getWorkflowStaticData' in raw
    state_stores = sorted(store_reads & store_writes)
    cross_run_state = bool(state_stores) or static_state or memory > 0 or vectors > 0

    approval = any(
        (short(n.get('type')) == 'wait'
         and (n.get('parameters') or {}).get('resume') in ('webhook', 'form'))
        or (n.get('parameters') or {}).get('operation') == 'sendAndWait'
        or re.search(r'approv|human.?review|sign.?off', str(n.get('name', '')), re.I)
        for n in live)
    error_handling = (bool((wf.get('settings') or {}).get('errorWorkflow'))
                      or 'errorTrigger' in counts
                      or any(n.get('onError') or n.get('continueOnFail') or n.get('retryOnFail')
                             for n in live))
    code_nodes = sum(counts[c] for c in CODE_NODES)
    subflows = counts.get('executeWorkflow', 0) + counts.get('toolWorkflow', 0)
    creds = sorted({k for n in live for k in (n.get('credentials') or {}).keys()})
    notes = [str((n.get('parameters') or {}).get('content', '')).strip()
             for n in nodes if short(n.get('type')) == 'stickyNote']
    notes = [x for x in notes if x]

    work_types = [t for t in types
                  if not (t.endswith('Trigger') or t in NON_SUFFIX_TRIGGERS) and t not in PLUMBING]
    apps = [pretty(t[:-4] if t.endswith('Tool') and len(t) > 4 else t)
            for t, _ in Counter(work_types).most_common()
            if t not in BRANCH_NODES and t not in CODE_NODES
            and not t.startswith(('lm', 'memory', 'outputParser', 'embeddings', 'textSplitter'))]
    apps = list(dict.fromkeys(apps))

    signals = {
        'steps': len(live),
        'disabled_steps': len([n for n in nodes if n.get('disabled')]),
        'node_types': dict(counts.most_common()),
        'triggers': triggers,
        'runs_per_day': None if runs_per_day is None else round(runs_per_day, 2),
        'free_text_input': free_text,
        'ai_agents': agents, 'ai_calls': llm_calls, 'ai_tools': tools,
        'ai_memory': memory, 'ai_knowledge_stores': vectors,
        'branches': branches,
        'code_steps': code_nodes,
        'costly_writes': {k: sorted(v) for k, v in costly.items()},
        'notifies': sorted(notify),
        'stores_read': sorted(store_reads), 'stores_written': sorted(store_writes),
        'cross_run_state': cross_run_state,
        'http_writes': http_writes,
        'approval_step': approval,
        'error_handling': error_handling,
        'sub_workflows': subflows,
        'credentials': creds,
        'active_in_export': wf.get('active'),
        'prompt_excerpt': (max(prompts, key=len)[:600] if prompts else ''),
        'notes_excerpt': (notes[0][:400] if notes else ''),
    }

    name = str(wf.get('name') or '').strip()
    if not name or name.lower() in ('workflow', 'my workflow'):
        stem = Path(file_path).stem
        folder = Path(file_path).parent.name
        name = folder if stem.lower() in ('workflow', 'export', 'index') and folder else (name or stem)
    entry = {
        'name': name,
        'dir': str(file_path),
        'paradigm': 'n8n',
        'basis': 'code',
        'autonomy_level': join_words(triggers, 3) or 'no trigger found',
        'purpose': draft_purpose(triggers, apps, has_ai),
        'signals': signals,
    }
    if total_in_file > 1:
        entry['source_note'] = f'workflow {index_in_file + 1} of {total_in_file} in one export file'
    entry.update(decide(signals))
    entry['evidence'] = evidence_lines(signals, apps)
    return entry


def draft_purpose(triggers, apps, has_ai):
    start = {'schedule': 'Runs on a schedule', 'webhook': 'Starts when another system calls it',
             'manual': 'Started by hand',
             'called by another workflow': 'A building block other workflows call',
             'error handler': 'Runs when another workflow fails'}
    lead = start.get(triggers[0], f'Starts on a {triggers[0]}') if triggers else 'No trigger found'
    body = f'; works with {join_words(apps, 4)}' if apps else ''
    return f'{lead}{body}.' + (' Uses AI.' if has_ai else '')


def evidence_lines(s, apps):
    out = []
    top = [f'{pretty(t)} x{c}' if c > 1 else pretty(t)
           for t, c in list(s['node_types'].items())[:5]]
    out.append(f"{s['steps']} steps: {', '.join(top)}"
               + (' ...' if len(s['node_types']) > 5 else ''))
    if 'schedule' in s['triggers']:
        out.append('Starts: ' + runs_phrase(s['runs_per_day']))
    elif s['triggers']:
        out.append('Starts: ' + join_words(s['triggers'], 3))
    else:
        out.append('Starts: no trigger found in the file')
    if s['ai_calls']:
        bits = []
        if s['ai_agents']:
            bits.append(f"{s['ai_agents']} AI agent step{'s' if s['ai_agents'] > 1 else ''}")
        other = s['ai_calls'] - s['ai_agents']
        if other:
            bits.append(f"{other} AI call{'s' if other > 1 else ''}")
        if s['ai_tools']:
            bits.append(f"{s['ai_tools']} tools handed to the AI")
        out.append('AI: ' + ', '.join(bits))
    else:
        out.append('AI: none')
    if s['free_text_input']:
        out.append('Reads free text from: ' + join_words(s['free_text_input'], 3))
    if s['branches']:
        out.append(f"Decisions: {s['branches']} IF / Switch branches")
    if s['costly_writes']:
        out.append('Writes that are costly to get wrong: ' + '; '.join(
            f'{k} ({join_words(v, 3)})' for k, v in s['costly_writes'].items()))
    if s['cross_run_state']:
        where = s['stores_read'] and sorted(set(s['stores_read']) & set(s['stores_written']))
        out.append('Remembers between runs' + (f": {join_words(where, 3)}" if where else ''))
    out.append('Approval step: ' + ('yes' if s['approval_step'] else 'none found'))
    if not s['error_handling']:
        out.append('Error handling: none found')
    if s['active_in_export'] is False:
        out.append('Marked inactive in the export')
    return out


# ── the rubric ────────────────────────────────────────────────────────────────
TRINITY_VALUE = {
    'keep': 'None. It already does its job where it is.',
    'wrap': ('An agent starts the workflow, a person approves the risky step, and every '
             'run with its cost is on record in one place.'),
    'rebuild': ('It runs as an agent with instructions a person can read and change, '
                'memory between runs, schedules, approvals and cost per run.'),
}


def decide(s):
    """signals -> verdict, reason, confidence, effort, risks, questions."""
    costly = s['costly_writes']
    costly_names = join_words([f'{k}' for k in costly], 3)
    high_volume = s['runs_per_day'] is not None and s['runs_per_day'] >= HIGH_VOLUME_RUNS_PER_DAY
    manual_only = s['triggers'] == ['manual']
    risks, questions = [], []

    judgment = []            # signs the workflow is doing a person's judgment
    if s['ai_agents']:
        judgment.append('an AI agent step makes the decisions')
    if s['ai_calls'] - s['ai_agents'] >= 2:
        judgment.append(f"{s['ai_calls'] - s['ai_agents']} separate AI calls chained together")
    if s['ai_calls'] and s['free_text_input']:
        judgment.append(f"AI reads free text from {join_words(s['free_text_input'], 2)}")
    if s['ai_calls'] and s['branches'] >= 3:
        judgment.append(f"AI output feeds {s['branches']} branches")
    if s['ai_calls'] and s['cross_run_state']:
        judgment.append('it keeps state between runs for the AI to use')
    if not s['ai_calls'] and s['free_text_input'] and s['branches'] > 5:
        judgment.append(f"{s['branches']} IF / Switch branches sort free text by fixed rules")

    if judgment:
        verdict = 'rebuild'
        strong = bool(s['ai_agents']) or len(judgment) >= 2
        confidence = 'high' if strong else 'medium'
        reason = ('This is judgment work, not a fixed sequence: '
                  + '; '.join(judgment[:3]) + '.')
        if high_volume:
            confidence = 'medium'
            risks.append(f"It runs {runs_phrase(s['runs_per_day'])}. An agent run each time "
                         'is expensive: keep a cheap fixed check in front and call the agent '
                         'only when there is something to decide.')
        if costly:
            risks.append(f'It writes to {costly_names}. Rebuild it with an approval step on '
                         'those writes, at least until it has a track record.')
        size = s['steps'] + 8 * s['sub_workflows']
        effort = 'Small' if size <= 12 else ('Large' if size > 45 else 'Medium')
        questions.append('How often do the prompts or rules in it get edited, and by whom?')
    elif high_volume:
        verdict, confidence, effort = 'keep', 'high', 'None'
        reason = (f"Fixed steps, run {runs_phrase(s['runs_per_day'])}. At that volume an agent "
                  'per run costs more than the work is worth, and a workflow engine is the '
                  'right tool.')
        if s['ai_calls']:
            confidence = 'medium'
            reason += ' The one AI call in it is a fixed step, not a decision-maker.'
        if costly and not s['approval_step']:
            risks.append(f'It writes to {costly_names} with no approval step. At this volume '
                         'approving each run is not realistic; add alerts on failures instead.')
    elif costly and not s['approval_step']:
        verdict, effort = 'wrap', 'Small'
        confidence = 'medium' if (s['http_writes'] or s['branches']) else 'high'
        reason = (f'The steps are fixed and should stay as they are, but it writes to '
                  f'{costly_names} and nobody approves the result. Keep the workflow; put '
                  'an agent in front that starts it, shows a person what is about to go out '
                  'and records the answer.')
        if s['ai_calls']:
            reason += ' Its single AI call is a fixed step and can stay inside the workflow.'
        questions.append('What does a wrong run cost here: an apology, a lost deal, money?')
    elif manual_only and (s['http_writes'] or s['stores_written'] or s['notifies']) and s['steps'] >= 4:
        verdict, confidence, effort = 'wrap', 'low', 'Small'
        reason = ('Someone starts this by hand and it changes other systems. If a person is '
                  'deciding when to run it and checking the outcome, an agent can take over '
                  'that part and leave the workflow untouched.')
        questions.append('Who starts this, how do they decide when, and what do they check after?')
    else:
        verdict, effort = 'keep', 'None'
        confidence = 'high' if (not s['ai_calls'] and s['branches'] <= 5) else 'medium'
        if s['ai_calls']:
            reason = ('A fixed pipeline with one AI call as a fixed step: no free-text '
                      'input, little branching, nothing remembered. An agent would not do '
                      'this better. Leave it alone.')
        elif s['approval_step'] and costly:
            reason = (f'Fixed steps, and its writes to {costly_names} already pass an '
                      'approval step inside the workflow. It is governed where it is. '
                      'Leave it alone.')
        else:
            reason = ('Plain fixed steps with nothing that needs judgment. It is cheap, '
                      'predictable and easy to see when it breaks. Leave it alone.')
        if s['branches'] > 5:
            reason += (f" It has {s['branches']} branches; if people keep adding rules to "
                       'it, look again.')

    if not s['error_handling'] and verdict != 'rebuild':
        risks.append('No error handling found: a failed run may go unnoticed. '
                     'Add a failure alert in the workflow tool itself.')
    if s['active_in_export'] is False:
        questions.append('The export marks it inactive. Is it still in use?')
    if s['code_steps'] >= 3:
        risks.append(f"{s['code_steps']} custom code steps: whoever wrote them is the only "
                     'documentation.')
    if 'called by another workflow' in s['triggers']:
        questions.append('It is a building block other workflows call. Decide it together '
                         'with the workflow that calls it.')
    questions.append('How often does it fail today, and who notices and fixes it?')

    return {
        'verdict': verdict, 'verdict_reason': reason, 'confidence': confidence,
        'effort': effort, 'trinity_value': TRINITY_VALUE[verdict],
        'risks': risks, 'questions': questions,
    }


# ── described inventory (Zapier, Make, anything without an export) ────────────
YES = {'yes', 'y', 'true', '1', 'x'}
HIGH = {'high', 'h', 'critical', 'severe'}


def parse_volume(text):
    """'500/day', '2000 per month', 'every 5 min', 12 -> runs per day or None."""
    if text is None:
        return None
    t = str(text).strip().lower().replace(',', '')
    if not t:
        return None
    m = re.search(r'every\s+(\d+)?\s*(min|hour|day|week)', t)
    if m:
        n = int(m.group(1) or 1)
        return {'min': 1440, 'hour': 24, 'day': 1, 'week': 1 / 7.0}[m.group(2)] / n
    m = re.search(r'(\d+(?:\.\d+)?)\s*(k)?', t)
    if not m:
        return None
    n = float(m.group(1)) * (1000 if m.group(2) else 1)
    if re.search(r'month|/mo|\bmo\b', t):
        return n / 30.0
    if re.search(r'week|/wk|\bwk\b', t):
        return n / 7.0
    if re.search(r'hour|/h\b', t):
        return n * 24
    if re.search(r'year|/y\b', t):
        return n / 365.0
    return n


def load_inventory(path):
    p = Path(path)
    text = p.read_text(encoding='utf-8-sig')
    suffix = p.suffix.lower()
    if suffix == '.csv':
        return [dict(r) for r in csv.DictReader(text.splitlines())]
    if suffix == '.json':
        data = json.loads(text)
    else:
        try:
            import yaml
            data = yaml.safe_load(text)
        except ImportError:
            data = mini_yaml(text)
    if isinstance(data, dict):
        data = data.get('automations') or data.get('zaps') or data.get('items') or []
    return [r for r in data if isinstance(r, dict)]


def mini_yaml(text):
    """A list of flat mappings ('- key: value'), enough for an inventory file."""
    rows, cur = [], None
    for line in text.splitlines():
        if not line.strip() or line.strip().startswith('#'):
            continue
        m = re.match(r'^\s*-\s+(.*)$', line)
        if m:
            cur = {}
            rows.append(cur)
            line = m.group(1)
        m = re.match(r'^\s*([\w \-]+?)\s*:\s*(.*)$', line)
        if m and cur is not None:
            cur[m.group(1).strip()] = m.group(2).strip().strip('"\'')
    return rows


def analyse_inventory_row(row, source):
    r = {re.sub(r'[\s\-]+', '_', str(k).strip().lower()): ('' if v is None else str(v).strip())
         for k, v in row.items() if k}

    def get(*names):
        for n in names:
            if r.get(n):
                return r[n]
        return ''

    name = get('name', 'automation', 'zap', 'title') or 'Unnamed automation'
    tool = (get('tool', 'platform', 'paradigm') or 'zapier').lower()
    trigger = get('trigger', 'starts', 'when')
    apps = [a.strip() for a in re.split(r'[;,|/]| and ', get('apps', 'app', 'tools')) if a.strip()]
    steps_text = get('steps', 'step_count', 'actions')
    steps = int(re.search(r'\d+', steps_text).group()) if re.search(r'\d+', steps_text) else None
    per_day = parse_volume(get('volume', 'runs', 'tasks', 'frequency'))
    uses_ai = get('uses_ai', 'ai', 'llm').lower() in YES
    approval = get('approval', 'human_approval', 'approved_by').lower() in YES | {'manual'}
    failure_cost = get('failure_cost', 'cost_of_failure', 'risk').lower()
    notes = get('notes', 'description', 'purpose', 'what_it_does')
    blob = ' '.join([trigger, notes, ' '.join(apps)]).lower()

    free_text = [w for w in ('email', 'message', 'chat', 'form', 'transcript', 'ticket',
                             'comment', 'reply', 'review') if re.search(rf'\b{w}', trigger.lower())]
    costly = {}
    for kind, members in COSTLY.items():
        hit = [a for a in apps if any(m.lower() in a.lower().replace(' ', '') for m in members)]
        if hit:
            costly[kind] = hit
    if failure_cost in HIGH and not costly:
        costly['a system the owner marked high-cost'] = apps[:2] or ['see notes']
    if failure_cost and failure_cost not in HIGH and failure_cost in ('low', 'l', 'none'):
        costly = {}

    signals = {
        'steps': steps or 0, 'disabled_steps': 0, 'node_types': {},
        'triggers': ['schedule'] if re.search(r'schedul|every|daily|hourly|weekly', blob) else
                    (['manual'] if re.search(r'manual|by hand|button', trigger.lower()) else ['event']),
        'runs_per_day': None if per_day is None else round(per_day, 2),
        'free_text_input': free_text,
        'ai_agents': 1 if (uses_ai and re.search(r'agent|decid|triage|classif|route', blob)) else 0,
        'ai_calls': 1 if uses_ai else 0, 'ai_tools': 0, 'ai_memory': 0, 'ai_knowledge_stores': 0,
        'branches': len(re.findall(r'\bpath|branch|filter|\bif\b', blob)),
        'code_steps': 0, 'costly_writes': costly, 'notifies': [],
        'stores_read': [], 'stores_written': [],
        'cross_run_state': bool(re.search(r'remember|lookup table|keeps? track|state', blob)),
        'http_writes': 0, 'approval_step': approval,
        'error_handling': True,      # not knowable from a description; do not flag it
        'sub_workflows': 0, 'credentials': [], 'active_in_export': None,
        'prompt_excerpt': '', 'notes_excerpt': notes[:400],
    }
    entry = {
        'name': name, 'dir': f'{source} (described)', 'paradigm': tool, 'basis': 'description',
        'autonomy_level': trigger or 'not stated',
        'purpose': notes or (f"{trigger}; works with {join_words(apps, 4)}." if apps else trigger),
        'owner': get('owner', 'team'),
        'signals': signals,
    }
    entry.update(decide(signals))
    if entry['confidence'] == 'high':
        entry['confidence'] = 'medium'       # a description is never high confidence
    ev = []
    if steps:
        ev.append(f'{steps} steps (as described)')
    if trigger:
        ev.append(f'Starts: {trigger}')
    if per_day is not None:
        ev.append('Volume: ' + runs_phrase(per_day))
    if apps:
        ev.append('Apps: ' + join_words(apps, 5))
    ev.append('AI: ' + ('yes' if uses_ai else 'none stated'))
    ev.append('Approval step: ' + ('yes' if approval else 'none stated'))
    if failure_cost:
        ev.append(f'Cost of a wrong run (owner says): {failure_cost}')
    entry['evidence'] = ev
    entry['questions'] = [q for q in entry['questions'] if 'export marks' not in q]
    return entry


# ── walk ──────────────────────────────────────────────────────────────────────
def scan_paths(paths, max_depth):
    entries, stats = [], {'json_files_read': 0, 'workflow_files': 0, 'unreadable': 0,
                          'duplicates_skipped': 0, 'multi_workflow_files': 0}
    seen = {}
    for root in paths:
        root = Path(root).expanduser()
        if root.is_file():
            files = [root]
        else:
            files = []
            base_depth = len(root.parts)
            for dirpath, dirnames, filenames in os.walk(root):
                dirnames[:] = sorted(d for d in dirnames if d not in PRUNE_DIRS)
                if len(Path(dirpath).parts) - base_depth >= max_depth:
                    dirnames[:] = []
                files.extend(Path(dirpath) / f for f in sorted(filenames)
                             if f.lower().endswith('.json'))
        for f in files:
            try:
                if f.stat().st_size > MAX_BYTES:
                    continue
                raw = f.read_bytes()
            except OSError:
                stats['unreadable'] += 1
                continue
            stats['json_files_read'] += 1
            if b'"nodes"' not in raw or b'"connections"' not in raw:
                continue
            try:
                obj = json.loads(raw.decode('utf-8-sig', errors='replace'))
            except ValueError:
                stats['unreadable'] += 1
                continue
            wfs = list(find_workflows(obj))
            if not wfs:
                continue
            stats['workflow_files'] += 1
            if len(wfs) > 1:
                stats['multi_workflow_files'] += 1
            for i, wf in enumerate(wfs):
                if not any(isinstance(n, dict) and short(n.get('type')) != 'stickyNote'
                           for n in wf.get('nodes', [])):
                    continue
                key = hashlib.sha1(json.dumps(
                    [str(wf.get('name')),
                     sorted((short(n.get('type')), str(n.get('name')))
                            for n in wf['nodes'] if isinstance(n, dict))],
                    sort_keys=True).encode()).hexdigest()
                if key in seen:
                    stats['duplicates_skipped'] += 1
                    seen[key].setdefault('also_found_in', []).append(str(f))
                    continue
                entry = analyse_workflow(wf, f, i, len(wfs))
                seen[key] = entry
                entries.append(entry)
    return entries, stats


def main():
    ap = argparse.ArgumentParser(description='Scan automations and suggest keep / wrap / rebuild.')
    ap.add_argument('paths', nargs='*', help='directories or files to scan for n8n workflows')
    ap.add_argument('--inventory', action='append', default=[],
                    help='CSV / JSON / YAML list of described automations (Zapier, Make, ...)')
    ap.add_argument('--max-depth', type=int, default=8)
    ap.add_argument('--out', help='write JSON here (default: stdout)')
    args = ap.parse_args()
    if not args.paths and not args.inventory:
        ap.error('give at least one path or --inventory file')

    entries, stats = scan_paths(args.paths, args.max_depth)
    for inv in args.inventory:
        try:
            rows = load_inventory(inv)
        except (OSError, ValueError) as e:
            print(f'ERROR: cannot read inventory {inv}: {e}', file=sys.stderr)
            sys.exit(2)
        entries.extend(analyse_inventory_row(r, Path(inv).name) for r in rows)
        stats['inventory_rows'] = stats.get('inventory_rows', 0) + len(rows)

    counts = Counter(e['verdict'] for e in entries)
    result = {'stats': stats,
              'verdict_counts': {k: counts.get(k, 0) for k in ('keep', 'wrap', 'rebuild')},
              'automations': entries}
    text = json.dumps(result, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text)
    else:
        print(text)
    print(f"Scanned {stats['json_files_read']} JSON files: {len(entries)} automations "
          f"({stats['duplicates_skipped']} duplicate copies skipped, "
          f"{stats['multi_workflow_files']} multi-workflow files split). "
          f"keep {counts.get('keep', 0)} / wrap {counts.get('wrap', 0)} / "
          f"rebuild {counts.get('rebuild', 0)}", file=sys.stderr)
    for e in entries:
        print(f"  {e['verdict']:<8} {e['confidence']:<6} {e['name'][:60]}", file=sys.stderr)


if __name__ == '__main__':
    main()
