import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { faq, userGuide, type HelpGroup } from '../content/help';

function matching(groups: HelpGroup[], query: string): HelpGroup[] {
  if (!query) return groups;
  return groups
    .map((group) => ({
      ...group,
      entries: group.entries.filter((entry) =>
        `${entry.title} ${entry.body}`.toLowerCase().includes(query)
      ),
    }))
    .filter((group) => group.entries.length > 0);
}

function Groups({ groups, expanded }: { groups: HelpGroup[]; expanded: boolean }) {
  return (
    <>
      {groups.map((group) => (
        <div className="help-group" key={group.title}>
          <h3>{group.title}</h3>
          {group.entries.map((entry) => (
            // The key changes with `expanded` so search results open and close again afterwards.
            <details className="help-entry" key={`${entry.title}-${expanded}`} open={expanded}>
              <summary>{entry.title}</summary>
              <p>{entry.body}</p>
              {entry.link && (
                <p>
                  <Link to={entry.link.to}>{entry.link.label}</Link>
                </p>
              )}
            </details>
          ))}
        </div>
      ))}
    </>
  );
}

/** Searchable user guide and FAQ. */
export function HelpTopics() {
  const [search, setSearch] = useState('');
  const query = search.trim().toLowerCase();
  const guideGroups = matching(userGuide, query);
  const faqGroups = matching(faq, query);

  return (
    <>
      <div className="help-search">
        <label htmlFor="help-search">Search help</label>
        <input
          id="help-search"
          type="search"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="For example: birth time"
        />
      </div>

      {query && guideGroups.length === 0 && faqGroups.length === 0 && (
        <p role="status">No help topics match “{search.trim()}”. Try another word or email us.</p>
      )}

      {guideGroups.length > 0 && (
        <section id="user-guide">
          <h2>User guide</h2>
          <Groups groups={guideGroups} expanded={Boolean(query)} />
        </section>
      )}

      {faqGroups.length > 0 && (
        <section id="faq">
          <h2>Frequently asked questions</h2>
          <Groups groups={faqGroups} expanded={Boolean(query)} />
        </section>
      )}
    </>
  );
}

export default HelpTopics;
