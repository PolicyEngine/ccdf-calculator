import { renderToStaticMarkup } from 'react-dom/server';
import { expect, it, vi } from 'vitest';
import ImpactPage, { metadata } from '@/app/impact/page';
import impact from '../../public/data/impact.json';
import served from '../../public/data/acf_served.json';

vi.mock('next/navigation', () => ({ useRouter: () => ({}), usePathname: () => '/impact' }));
vi.mock('./StateMap', () => ({ default: () => null }));
vi.mock('./RankingChart', () => ({ default: () => null }));

// Server rendering doesn't run the loading effect. Seed the loaded state
// and select the comparison metric, leaving the sorting defaults intact.
const state = vi.hoisted(() => [] as unknown[]);
vi.mock('react', async (load) => {
  const react = await load<typeof import('react')>();
  return {
    ...react,
    useState: (initial: unknown) => react.useState(state.length ? state.shift() : initial),
  };
});

function renderPopulation(model: typeof impact | null = impact, acf = served) {
  state.push(null, model, acf, false, 'served_per_100');
  return renderToStaticMarkup(<ImpactPage />);
}

it('rounds the national count and share and explains how siblings are counted', () => {
  const html = renderPopulation();
  expect(html).toContain('Children in qualifying families</span><span class="stat-tile-value">16.9M');
  expect(html).toContain('31.4% of children under 13');
  expect(html).toContain('siblings who may not individually qualify');
  expect(html).toContain('not a current take-up rate');
});

it('dates the national ratio in its own label', () => {
  expect(renderPopulation()).toContain(
    'FY2023 served / modeled 2026 children in qualifying families (%)</span><span class="stat-tile-value">9.5</span>',
  );
});

it('uses both file years in the headline, selector, ranking and table', () => {
  const html = renderPopulation(
    { ...impact, year: 2030 },
    { ...served, source: { ...served.source, fiscal_year: 2028 } },
  );
  const label = 'FY2028 served / modeled 2030 children in qualifying families (%)';
  expect(html).toContain(`class="stat-label">${label}</span>`);
  expect(html).toContain(`value="served_per_100" selected="">${label}</option>`);
  expect(html).toContain(`<h2>Ranked by ${label}</h2>`);
  expect(html).toContain(`>${label}</button>`);
});

it('describes family subsidies in the page metadata', () => {
  expect(metadata.description).toMatch(/children in families receiving a modeled subsidy/i);
  expect(metadata.description).not.toMatch(/eligible children/i);
});

it('describes the family measure when estimates are unavailable', () => {
  const html = renderPopulation(null);
  expect(html).toContain('Population estimates are not computed yet');
  expect(html).toContain('share of children under 13 in qualifying families');
  expect(html).not.toMatch(/eligible (children|share|population)|children and families the model would pay/i);
});

it('describes both annual subsidies as scenarios and identifies reported expenses', () => {
  const tiles = renderPopulation().match(/Potential annual subsidy<\/span>.*?<\/div>/g);
  expect(tiles).toHaveLength(2);
  for (const tile of tiles!) {
    expect(tile).toContain('Hypothetical annual scenario');
    expect(tile).not.toMatch(/upper bound/i);
  }
  expect(tiles![1]).toContain('reported expenses');
});
