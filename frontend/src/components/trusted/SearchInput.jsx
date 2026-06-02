import React, { useState } from 'react';
import './SearchInput.css';

const SearchInput = ({ onSearch, placeholder = 'Search knowledge graph...' }) => {
  const [query, setQuery] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (onSearch) {
      onSearch(query);
    }
  };

  const handleChange = (e) => {
    setQuery(e.target.value);
  };

  return (
    <form className="search-input" onSubmit={handleSubmit}>
      <div className="search-input-container">
        <input
          type="text"
          value={query}
          onChange={handleChange}
          placeholder={placeholder}
          className="search-input-field"
        />
        <button type="submit" className="search-input-button">
          <span className="search-icon">🔍</span>
          Search
        </button>
      </div>
      {query.length > 0 && (
        <button type="button" className="search-clear" onClick={() => setQuery('')}>
          <span className="clear-icon">✕</span>
          Clear
        </button>
      )}
    </form>
  );
};

export default SearchInput;
