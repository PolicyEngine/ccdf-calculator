import type { Metadata } from 'next';
import Impact from '@/components/Impact';

export const metadata: Metadata = {
  title: 'Child care subsidy population impact by state | PolicyEngine',
  description:
    'State estimates of children in families receiving a modeled subsidy, the number of qualifying families and the potential annual child care subsidy.',
  alternates: { canonical: 'https://policyengine.org/us/ccdf-calculator/impact' },
};

export default function ImpactPage() {
  return <Impact />;
}
