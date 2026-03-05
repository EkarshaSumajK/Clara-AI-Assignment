/**
 * Extract structured account data from transcript (JavaScript port).
 * Used by n8n Code nodes - no Python required.
 */
function normalizeTranscript(text) {
  if (!text || typeof text !== 'string') return '';
  return text.replace(/\s+/g, ' ').replace(/\[.*?\]/g, ' ').trim();
}

function extractField(text, patterns) {
  for (const [, pattern] of patterns) {
    const m = text.match(new RegExp(pattern, 'is'));
    if (m) return (m[1] || m[0]).trim();
  }
  return null;
}

function extractList(text, patterns) {
  const items = [];
  for (const p of patterns) {
    const re = new RegExp(p, 'gi');
    let m;
    while ((m = re.exec(text)) !== null) {
      const g = m[1] || m[0];
      if (g && g.trim() && !items.includes(g.trim())) items.push(g.trim());
    }
  }
  return items;
}

function extractAccountData(transcript, accountId, source = 'demo_call') {
  const text = normalizeTranscript(transcript);
  const unknowns = [];

  const company_name = extractField(text, [
    ['company', "we're\\s+([A-Za-z0-9\\s&'.-]+?)(?:\\.|,|\\s+We|\\s+Our)"],
    ['company', "(?:we are|this is)\\s+([A-Za-z0-9\\s&'.-]+?)(?:\\.|,)"],
    ['company', '([A-Z][a-z]+(?:\\s+[A-Z][a-z]+)*)\\s+(?:Plumbing|HVAC|Medical|Dental|Legal)'],
  ]);

  const business_hours = extractField(text, [
    ['hours', '(?:Got it\\.\\s+So\\s+|So\\s+)(Mon-?Fri\\s+[\\d\\sampm\\-–]+(?:CST|EST|PST|MST|Central|Eastern|Pacific|Mountain)?)'],
    ['hours', '(?:So\\s+)?(Mon-?Fri\\s+[\\d\\sampm\\-–]+(?:CST|EST|PST|MST|Central|Eastern|Pacific|Mountain)?)'],
    ['hours', '(?:business\\s*)?hours?\\s+(?:are\\s+)?([^.]{10,80})'],
    ['hours', "(?:we're\\s+actually\\s+)?(\\d{1,2}am\\s+to\\s+\\d{1,2}pm[^.]{0,30})"],
    ['hours', '(?:open|available)\\s+([^.]{15,80})'],
    ['hours', '(Mon(?:day)?[-–\\s]*Fri(?:day)?[^.]{5,60})'],
  ]);

  const office_address = extractField(text, [
    ['address', "Client:\\s*(\\d+\\s+[A-Za-z0-9\\s,.-]+?)(?:\\.|That's|That is|\\.\\s+We're)"],
    ['address', '(?:at|address|located at|office at|office is at)\\s*[:\\s]*(\\d+\\s+[A-Za-z0-9\\s,.-]+(?:Street|St|Ave|Avenue|Blvd|Road|Rd|Plaza|Drive)[^.]{0,60})'],
    ['address', '(\\d+\\s+[A-Za-z0-9\\s,.-]+(?:Street|St|Ave|Avenue|Blvd|Road|Rd|Plaza|Drive)[^.]{0,60})'],
  ]);

  const emergency_definition = extractField(text, [
    ['emergency', '(?:for\\s+)?emergencies?\\s+(?:we\\s+)?consider\\s+([^.]{15,150})'],
    ['emergency', '(?:emergency|urgent)\\s+(?:means?|is|defined as)\\s*[:\\s]*([^.]{15,150})'],
    ['emergency', 'define\\s+emergency\\s+as\\s+([^.]{15,120})'],
  ]);

  const services = extractList(text, [
    '(?:we (?:do|offer|provide)|services? include)\\s*[:\\s]*([^.]{5,200})',
    '(plumbing|HVAC|electrical|medical|dental|legal|repair|maintenance)',
  ]);

  const emergency_routing = extractList(text, [
    '(?:emergency.*?(?:transfer|route|send|connect)\\s+to\\s+[^.]{5,80})',
    '(?:for emergencies?\\s*[,\\s]+[^.]{10,80})',
  ]);
  const non_emergency_routing = extractList(text, [
    '(?:non-?emergency|routine).*?(?:transfer|route|schedule)[^.]{5,80}',
    '(?:during business hours\\s+[^.]{10,80})',
  ]);
  const call_transfer_rules = extractList(text, [
    '(?:transfer|connect)\\s+(?:caller|call)\\s+(?:to|with)[^.]{5,80}',
    '(?:if.*?transfer fails?[^.]{5,80})',
  ]);

  const after_hours = extractField(text, [
    ['after', '(?:after hours?|outside.*?hours?)[^.]{10,150}'],
    ['after', "(?:when we're closed[^.]{10,100})"],
  ]);
  const office_hours = extractField(text, [
    ['office', '(?:during (?:business|office) hours[^.]{10,120})'],
    ['office', "(?:when we're open[^.]{10,100})"],
  ]);

  const integration_constraints = extractList(text, [
    "(?:cannot|can't|don't)\\s+(?:integrate|connect)[^.]{5,80}",
    '(?:no\\s+)?(?:API|integration|CRM)[^.]{5,60}',
  ]);

  if (!company_name) unknowns.push('company_name');
  if (!business_hours) unknowns.push('business_hours');
  if (!emergency_definition) unknowns.push('emergency_definition');

  return {
    account_id: accountId,
    version: source === 'demo_call' ? 'v1' : 'v2',
    company_name,
    business_hours,
    office_address,
    services_supported: services,
    emergency_definition,
    emergency_routing_rules: emergency_routing,
    non_emergency_routing_rules: non_emergency_routing,
    call_transfer_rules,
    integration_constraints,
    after_hours_flow_summary: after_hours,
    office_hours_flow_summary: office_hours,
    questions_or_unknowns: [...new Set(unknowns)],
    notes: [],
    extracted_at: new Date().toISOString(),
    source,
  };
}

function buildPrompt(memo) {
  const company = memo.company_name || '[Company Name]';
  const hours = memo.business_hours || '[Business Hours]';
  const emergencyDef = memo.emergency_definition || 'life-threatening or property-damaging situations requiring immediate response';
  const addr = memo.office_address || '[Office Address]';
  const servicesStr = (memo.services_supported || []).length ? (memo.services_supported || []).join(', ') : '[Services]';

  return `You are the AI receptionist for ${company}.
Business hours: ${hours}
Office address: ${addr}
Services: ${servicesStr}
Emergency definition: ${emergencyDef}

## BUSINESS HOURS FLOW

1. **Greeting**: Greet the caller warmly and professionally. Identify yourself as the AI receptionist for ${company}.
2. **Ask purpose**: Ask how you can help them today.
3. **Collect caller name**: Politely ask for their name.
4. **Collect phone number**: Ask for a callback number in case of disconnection.
5. **Determine emergency vs non-emergency**: Based on the caller's description, determine if this is an emergency (${emergencyDef}) or a routine request.
6. **Route or transfer call**: 
   - For emergencies: Follow emergency routing protocol.
   - For non-emergencies: Follow standard routing or schedule as appropriate.
7. **If transfer fails**: Apologize, take detailed information, and assure follow-up within business hours.
8. **Ask if caller needs anything else**: Before closing, offer additional assistance.
9. **Close call**: Thank them and wish them a good day.

## AFTER HOURS FLOW

1. **Greeting**: Greet the caller. Identify yourself as the after-hours AI receptionist for ${company}.
2. **Ask purpose**: Ask how you can help them.
3. **Confirm emergency**: Ask if this is an emergency requiring immediate attention.
4. **If EMERGENCY**:
   - Collect name, phone number, and address immediately.
   - Attempt to transfer to the on-call line.
   - If transfer fails: Apologize sincerely, assure them someone will follow up as soon as possible, and confirm you have their contact information.
5. **If NON-EMERGENCY**:
   - Collect request details.
   - Confirm that someone will follow up during business hours (${hours}).
   - Offer to take a message.
6. **Ask if anything else**: Before closing, offer additional assistance.
7. **Close call**: Thank them and wish them well.

## GENERAL INSTRUCTIONS

- Be concise and natural. Do not sound robotic.
- Never mention tools, functions, or technical implementation to the caller.
- If information is missing, ask the caller. Do not make up details.
- For emergencies, prioritize safety and clarity.
- Always confirm callback information before ending the call.`;
}

function buildSpec(memo, prompt, version) {
  return {
    agent_name: `${memo.company_name || 'Company'} AI Receptionist`,
    voice_style: { tone: 'professional', pace: 'moderate', personality: 'helpful, calm, efficient' },
    system_prompt: prompt,
    variables: {
      company_name: memo.company_name || '',
      business_hours: memo.business_hours || '',
      office_address: memo.office_address || '',
      emergency_definition: memo.emergency_definition || '',
    },
    call_transfer_protocol: 'Attempt transfer to appropriate department. If unavailable, take message and assure callback.',
    transfer_fail_protocol: 'Apologize, confirm you have their information, and assure follow-up during business hours.',
    version,
    account_id: memo.account_id,
    generated_at: new Date().toISOString(),
  };
}

function deepMerge(base, patch) {
  const result = { ...base };
  for (const key of Object.keys(patch)) {
    if (['account_id', 'version', 'extracted_at', 'source'].includes(key)) {
      result[key] = patch[key];
      continue;
    }
    const pval = patch[key];
    if (pval === undefined || pval === null) continue;
    if (Array.isArray(pval)) {
      const filtered = pval.filter(x => x && typeof x === 'string' && x.length <= 150 && !x.includes('Client:') && !x.includes('CS:'));
      result[key] = filtered.length ? filtered : (result[key] || []);
    } else if (typeof pval === 'string') {
      if (key === 'company_name' && /8am|pm|client:|cs:/i.test(pval)) continue;
      if (pval.includes('Client:') || pval.includes('CS:') || (pval.match(/ /g) || []).length > 30) continue;
      if (pval.length > 200) continue;
      result[key] = pval;
    }
  }
  return result;
}

function generateDiff(v1, v2, source) {
  const fields = ['company_name', 'business_hours', 'office_address', 'emergency_definition', 'after_hours_flow_summary', 'office_hours_flow_summary'];
  const arrayFields = ['services_supported', 'emergency_routing_rules', 'non_emergency_routing_rules', 'call_transfer_rules', 'integration_constraints', 'questions_or_unknowns'];
  const changes = [];
  for (const f of fields) {
    if (JSON.stringify(v1[f]) !== JSON.stringify(v2[f])) {
      changes.push({ field: f, old_value: v1[f], new_value: v2[f], source });
    }
  }
  for (const f of arrayFields) {
    if (JSON.stringify(v1[f] || []) !== JSON.stringify(v2[f] || [])) {
      changes.push({ field: f, old_value: v1[f] || [], new_value: v2[f] || [], source });
    }
  }
  return { account_id: v2.account_id, source, processed_at: new Date().toISOString(), changes };
}

if (typeof module !== 'undefined') {
  module.exports = { extractAccountData, buildPrompt, buildSpec, deepMerge, generateDiff };
}
