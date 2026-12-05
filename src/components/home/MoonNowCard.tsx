import React from 'react';
import { Link } from 'react-router-dom';
import { describeMoon, useMoonNow } from '../../hooks/useMoonNow';

/** What the home page can show anyone: the Moon as it is now. */
export function MoonNowCard() {
  const { moon, failed } = useMoonNow();

  return (
    <article className="insight-card insight-card--compact">
      <div className="insight-card__header">
        <div className="insight-card__copy">
          <span className="insight-card__eyebrow">Moon now</span>
          <h3 className="insight-card__headline">
            {moon ? `${moon.emoji} ${moon.phase_name}` : failed ? 'Moon data unavailable' : '…'}
          </h3>
        </div>
      </div>

      <div className="insight-card__metrics">
        {moon && (
          <div className="insight-card__metric insight-card__metric--wide">
            <span>In the sky</span>
            <strong>{describeMoon(moon)}</strong>
          </div>
        )}
        <div className="insight-card__metric insight-card__metric--wide">
          <span>Your daily brief</span>
          <strong>
            <Link to="/reading">Create a profile</Link> and this page shows your own day and week.
          </strong>
        </div>
      </div>
    </article>
  );
}

export default MoonNowCard;
