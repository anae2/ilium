import React from 'react';
import './FactList.css';

const FactList = ({ facts, options = {} }) => {
  const { 
    searchTerm = '', 
    sortBy = 'recent', 
    showTags = true,
    maxFacts = 50
  } = options;

  // Filter facts based on search term
  let filteredFacts = facts;
  if (searchTerm.trim() !== '') {
    const term = searchTerm.toLowerCase();
    filteredFacts = facts.filter(fact => {
      const contentOrDescription = (fact.content || fact.description || '').toLowerCase();
      const contentMatch = contentOrDescription.includes(term);
      let tagMatch = false;
      if (fact.tags && fact.tags.length > 0) {
        tagMatch = fact.tags.some(tag => tag.toLowerCase().includes(term));
      }
      return contentMatch || tagMatch;
    });
  }

  // Sort facts
  let sortedFacts = [...filteredFacts];
  if (sortBy === 'recent') {
    sortedFacts.sort((a, b) => {
      const timeA = a.timestamp ? new Date(a.timestamp).getTime() : 0;
      const timeB = b.timestamp ? new Date(b.timestamp).getTime() : 0;
      return timeB - timeA; // Descending (newest first)
    });
  } else if (sortBy === 'oldest') {
    sortedFacts.sort((a, b) => {
      const timeA = a.timestamp ? new Date(a.timestamp).getTime() : 0;
      const timeB = b.timestamp ? new Date(b.timestamp).getTime() : 0;
      return timeA - timeB; // Ascending (oldest first)
    });
  } else if (sortBy === 'alphabetical') {
    sortedFacts.sort((a, b) => {
      const textA = (a.content || a.description || '').toLowerCase();
      const textB = (b.content || b.description || '').toLowerCase();
      return textA.localeCompare(textB);
    });
  }

  // Limit to maxFacts
  sortedFacts = sortedFacts.slice(0, maxFacts);

  if (sortedFacts.length === 0) {
    return (
      <div className="fact-list empty">
        <div className="fact-list-content">
          <p>No facts match the current filters.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="fact-list">
      <div className="fact-list-header">
        <h3>Facts List</h3>
        <p className="fact-list-count">{sortedFacts.length} facts displayed</p>
      </div>
      <div className="fact-list-content">
        <ul className="facts-list">
          {sortedFacts.map((fact, index) => (
            <li key={index} className="fact-item">
              <div className="fact-content">
                <p>{fact.content || fact.description || 'No content'}</p>
                {showTags && fact.tags && fact.tags.length > 0 && (
                  <div className="fact-tags">
                    {fact.tags.map((tag, tagIndex) => (
                      <span key={tagIndex} className="fact-tag">{tag}</span>
                    ))}
                  </div>
                )}
              </div>
              <div className="fact-meta">
                <span className="fact-date">
                  {fact.timestamp ? new Date(fact.timestamp).toLocaleString() : 'Unknown date'}
                </span>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
};

export default FactList;
