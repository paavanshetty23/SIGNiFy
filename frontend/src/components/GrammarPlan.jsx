export default function GrammarPlan({ plan }) {
  if (!plan) return null;
  if (plan.mode === 'vocabulary') return <p className="mt-4 text-amber-900">Vocabulary review uses input order. It does not translate sentences.</p>;
  return <section className="my-4 space-y-3 rounded-xl bg-mist p-5" aria-label="ISL sentence plan">
    <h3>ISL sentence plan, awaiting signer review</h3>
    <p className="text-base">Input: {plan.input_text}</p>
    <p className="text-3xl font-bold leading-tight break-words">{plan.gloss || 'No supported clause analysis'}</p>
    <p className="text-base">{plan.can_render ? 'A candidate animation can be built for this supported construction.' : 'Full animation requires additional signs, context, or a reviewed construction.'}</p>
    {(plan.clauses || []).map(clause => <div key={clause.id} className="border-t border-teal-200 pt-2 text-base">
      <p>Clause {clause.id + 1}: {clause.features.clause_type.replaceAll('_', ' ')}, {clause.features.polarity}, tense: {clause.features.tense}, aspect: {clause.features.aspect}</p>
      <p>Roles: {clause.units.map(unit => `${unit.gloss} (${unit.role.replaceAll('_', ' ')})`).join(' → ') || 'Unresolved'}</p>
      {clause.structure?.length > 0 && <ol className="ml-4 list-decimal">
        {clause.structure.map(part => <li key={part.char_start}>
          {part.relation.replaceAll('_', ' ')} · {plan.input_text.slice(part.char_start, part.char_end)}
          {part.candidate_gloss && ` → ${part.candidate_gloss}`}
        </li>)}
      </ol>}
      {clause.nonmanuals.length > 0 && <p>Face/head cues: {clause.nonmanuals.map(cue => `${cue.kind.replaceAll('_', ' ')} across the ${cue.scope}`).join('; ')}</p>}
      {clause.unresolved_input.length > 0 && <p className="font-semibold">Unresolved input: {clause.unresolved_input.join(' ')}</p>}
      {clause.omissions.length > 0 && <details><summary>English forms represented without separate signs</summary><ul className="list-disc pl-5">{clause.omissions.map((item, index) => <li key={index}>{item.form}: {item.reason}</li>)}</ul></details>}
    </div>)}
    {plan.missing_motions?.length > 0 && <p className="font-semibold">Missing motions: {plan.missing_motions.join(', ')}</p>}
    {plan.issues?.length > 0 && <ul className="list-disc pl-5 text-base space-y-1">{plan.issues.map((issue, index) => <li key={index}>Clause {issue.clause_id + 1}: {issue.message}</li>)}</ul>}
    <p className="text-sm text-gray-700">This bounded research profile does not cover general ISL, discourse, classifiers, role shift, or regional variation. Glosses alone are not a complete translation.</p>
    <p className="text-sm text-gray-700">The polar-question cue is an experimental IPSL-source profile and needs regional ISL review.</p>
    <details className="text-base"><summary>Grammar research sources</summary><ul className="list-disc pl-5">{plan.sources?.map(source => <li key={source.id}><a className="text-teal-800 underline" href={source.url} target="_blank" rel="noreferrer">{source.title}</a></li>)}</ul></details>
  </section>;
}
