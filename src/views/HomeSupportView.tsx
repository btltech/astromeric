import React from 'react';
import { DocumentMeta } from '../components/DocumentMeta';
import { getRouteMeta } from '../seo/routeMeta';
import { CTASection } from '../components/home/CTASection';
import { FeatureCard } from '../components/home/FeatureCard';
import { HeroSection } from '../components/home/HeroSection';
import { MoonNowCard } from '../components/home/MoonNowCard';
import { TodayBrief } from '../components/home/TodayBrief';
import { useActiveProfile } from '../hooks';
import './HomeSupportView.css';

const productFeatures = [
  {
    eyebrow: 'Daily insight',
    title: 'A clear signal every morning',
    description: 'Today’s headline, your next move, your personal day and the Moon — in one view.',
    href: '/reading',
    linkLabel: 'See a preview',
  },
  {
    eyebrow: 'Birth chart',
    title: 'Read your chart without the noise',
    description:
      'Placements, aspects, and patterns in a structured view that is easy to scan and navigate.',
    href: '/charts',
    linkLabel: 'See a preview',
  },
  {
    eyebrow: 'Numerology',
    title: 'Year, month, and day cycles in one place',
    description:
      'Your Life Path, personal year, and daily number — visible and connected, not scattered.',
    href: '/numerology',
    linkLabel: 'See a preview',
  },
  {
    eyebrow: 'Timing',
    title: 'Know the best windows before you decide',
    description:
      'Check timing before a call, a launch, or a difficult conversation. Plain language, no jargon.',
    href: '/tools',
    linkLabel: 'See a preview',
  },
] as const;

const howItWorksSteps = [
  {
    step: '1',
    title: 'Create your profile',
    description: 'Add your birth date, time, and location. Takes two minutes, done once.',
  },
  {
    step: '2',
    title: "Read today's signal",
    description: 'This page becomes your daily brief: headline, next move, and the week ahead.',
  },
  {
    step: '3',
    title: 'Go deeper when you want',
    description: 'Open your birth chart, numbers, compatibility, and timing from the same profile.',
  },
] as const;

export function HomeSupportView() {
  const { activeProfile } = useActiveProfile();

  if (activeProfile) {
    return (
      <>
        <DocumentMeta title={getRouteMeta('/').title} description={getRouteMeta('/').description} />
        <TodayBrief key={activeProfile.id} profile={activeProfile} />
      </>
    );
  }

  return (
    <>
      <DocumentMeta title={getRouteMeta('/').title} description={getRouteMeta('/').description} />

      <div className="home-premium">
        <HeroSection
          title="Your birth chart, core numbers, and daily timing — in one clear view."
          description="AstroNumeric turns three systems into a single daily signal you can read and act on in seconds."
          primaryLabel="Start Your Free Reading"
          primaryTo="/reading"
          secondaryLabel="See How It Works"
          secondaryHref="#how-it-works"
          aside={<MoonNowCard />}
        />

        <section id="how-it-works" className="home-premium__section">
          <div className="home-premium__section-intro">
            <h2 className="home-premium__section-title">
              From profile to insight in under a minute.
            </h2>
            <p className="home-premium__section-desc">Three steps. No complicated setup.</p>
          </div>
          <div className="how-it-works__steps">
            {howItWorksSteps.map((step) => (
              <div key={step.step} className="how-it-works__step">
                <span className="how-it-works__badge">{step.step}</span>
                <h3 className="how-it-works__step-title">{step.title}</h3>
                <p className="how-it-works__step-description">{step.description}</p>
              </div>
            ))}
          </div>
        </section>

        <section id="what-you-get" className="home-premium__section">
          <div className="home-premium__section-intro">
            <h2 className="home-premium__section-title">
              Everything you need, nothing you don&apos;t.
            </h2>
            <p className="home-premium__section-desc">
              Start with a daily signal, go deeper when you want more context.
            </p>
          </div>

          <div className="home-premium__feature-grid home-premium__feature-grid--four">
            {productFeatures.map((feature) => (
              <FeatureCard
                key={feature.title}
                eyebrow={feature.eyebrow}
                title={feature.title}
                description={feature.description}
                href={feature.href}
                linkLabel={feature.linkLabel}
              />
            ))}
          </div>
        </section>

        <CTASection
          eyebrow="Ready when you are"
          title="Your signal is waiting. It takes two minutes to set up."
          description="One profile unlocks your daily reading, birth chart, numerology cycles, and compatibility — all connected."
          primaryLabel="Start Your Free Reading"
          primaryTo="/reading"
          secondaryLabel="Open Birth Chart"
          secondaryTo="/charts"
        />
      </div>
    </>
  );
}

export default HomeSupportView;
