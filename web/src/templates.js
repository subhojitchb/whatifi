const row = (slug, kind, value = '', formula = '', undefinable = false) => ({ slug, kind, value, formula, undefinable })

export const TEMPLATES = {
  hiring: { label: 'Hiring', name: 'Should we hire?', question: 'Can profit absorb another salary?', rows: [
    row('revenue', 'uncertain', '80000'), row('operating_expenses', 'decision', '50000'), row('new_salary', 'decision', '0'),
    row('profit', 'derived', '', 'revenue - operating_expenses - new_salary')] },
  expansion: { label: 'Expansion', name: 'Should we expand?', question: 'Will new revenue cover the cost of expanding?', rows: [
    row('revenue', 'uncertain', '80000'), row('extra_revenue', 'uncertain', '0'), row('operating_expenses', 'decision', '50000'),
    row('expansion_cost', 'decision', '0'), row('profit', 'derived', '', 'revenue + extra_revenue - operating_expenses - expansion_cost')] },
  runway: { label: 'Runway', name: 'How long can we last?', question: 'How many months does the money last?', rows: [
    row('initial_capital', 'fixed', '500000'), row('revenue', 'uncertain', '30000'), row('operating_expenses', 'decision', '50000'),
    row('monthly_burn', 'derived', '', 'max(0, operating_expenses - revenue)'),
    row('cash_runway', 'derived', '', 'initial_capital / monthly_burn', true)] },
}
