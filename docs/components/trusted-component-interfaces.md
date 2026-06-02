# Trusted Component Interfaces

This document defines the interfaces, accessibility attributes, and responsive behavior for all trusted components in the Ilium PKA system'"'"'s self-developing UI.

## Component Interface Standards

All trusted components must adhere to the following interface standards:

### Props Interface
Each component must define a clear props interface with:
- Required props (marked as such)
- Optional props with default values
- Type definitions for all props
- Description of what each prop does

### Events Interface
Components that emit events must define:
- Event names
- Event payload structure
- When events are emitted

### Styling Interface
Components should support:
- Custom CSS classes
- Style overrides
- Theming capabilities

## Component Specifications

### EntityCard

#### Props Interface
```typescript
interface EntityCardProps {
  entity: {
    id?: string;
    name?: string;
    type?: string;
    summary?: string;
    facts?: string[];
    created_at?: number; // Unix timestamp
    updated_at?: number; // Unix timestamp
    [key: string]: any;
  };
}
```

#### Accessibility Attributes
- Role: `region` (or `article` if standalone)
- Aria-label: Should include entity name and type when available
- Keyboard navigable: Tabindex = 0 if interactive
- Color contrast: Minimum 4.5:1 for text/background
- Focus visible: Clear focus indicator for keyboard users

#### Responsive Behavior
- Mobile (< 640px): Full width, vertical stacking
- Tablet (640px - 1024px): Max-width 300px, horizontal layout possible
- Desktop (> 1024px): Max-width 350px, can be in grid layout
- Images/icons: Scale appropriately, maintain aspect ratio

### TimelineStrip

#### Props Interface
```typescript
interface TimelineStripProps {
  facts: Array<{
    id?: string;
    content?: string;
    description?: string;
    timestamp?: number; // Unix timestamp
    [key: string]: any;
  }>;
  options?: {
    dateFormat?: '"'"'relative'"'"' | '"'"'absolute'"'"';
    maxFacts?: number;
    showIcons?: boolean;
  };
}
```

#### Accessibility Attributes
- Role: `region` with aria-label="Timeline of facts"
- Each timeline item: Role="group" with appropriate labeling
- Time elements: Use `<time>` tag with datetime attribute when possible
- Color contrast: Ensure dots and lines meet contrast requirements
- Keyboard navigation: Arrow keys to navigate between items (if interactive)

#### Responsive Behavior
- Mobile: Vertical timeline, full width
- Tablet: Vertical timeline with potential for horizontal on larger tablets
- Desktop: Horizontal timeline option available
- Collapse/expand: Long timelines can be collapsed on mobile

### FactList

#### Props Interface
```typescript
interface FactListProps {
  facts: Array<{
    id?: string;
    content?: string;
    description?: string;
    tags?: string[];
    timestamp?: number; // Unix timestamp
    [key: string]: any;
  }>;
  options?: {
    searchTerm?: string;
    sortBy?: '"'"'recent'"'"' | '"'"'oldest'"'"' | '"'"'alphabetical'"'"';
    showTags?: boolean;
    maxFacts?: number;
  };
}
```

#### Accessibility Attributes
- Role: `region` with aria-label="List of facts"
- List: Proper semantic `<ul>`/`<ol>` structure
- List items: Role="option" if selectable, otherwise semantic text
- Search input: Proper label association if search is implemented
- Sort controls: Accessible dropdown or buttons
- Color contrast: Text/background meets WCAG AA

#### Responsive Behavior
- Mobile: Full width cards, vertical stacking
- Tablet: Two-column layout possible
- Desktop: Multi-column grid layout
- Search/sort controls: Always accessible and usable
- Fact cards: Consistent height for grid alignment

### AgentStatusBadge (Trusted Version)

#### Props Interface
```typescript
interface AgentStatusBadgeProps {
  status: '"'"'idle'"'"' | '"'"'thinking'"'"' | '"'"'executing'"'"' | '"'"'waiting'"'"' | '"'"'error'"'"' | '"'"'completed'"'"';
  size?: number; // pixels, default 20
}
```

#### Accessibility Attributes
- Role: `status` or `alert` depending on status
- Aria-live: `polite` for most statuses, `assertive` for errors
- Color: Not sole indicator of status (text label also provided)
- Size: Minimum 24x24px for touch targets
- Focus: Not typically focusable unless interactive

#### Responsive Behavior
- Scales proportionally with size prop
- Maintains aspect ratio
- Text label remains readable at all sizes

### SearchInput

#### Props Interface
```typescript
interface SearchInputProps {
  onSearch: (query: string) => void;
  placeholder?: string;
  value?: string; // for controlled component
}
```

#### Accessibility Attributes
- Role: `searchbox` (implicit with proper label)
- Label: Visible or aria-label="Search knowledge graph"
- Placeholder: Provides hint but doesn'"'"'t replace label
- Button: Accessible name="Search" or uses icon with aria-label
- Clear button: Aria-label="Clear search"
- Keyboard: Enter submits, Escape clears (if implemented)
- Error handling: Associated with input via aria-describedby

#### Responsive Behavior
- Mobile: Full width input
- Tablet: Input and button on same line
- Desktop: Can be in toolbar or form layout
- Icon: Scales appropriately
- Touch targets: Minimum 44x44px

### GraphMiniView

#### Props Interface
```typescript
interface GraphMiniViewProps {
  data: {
    nodes: Array<{
      id?: string;
      label?: string;
      type?: string;
      x?: number;
      y?: number;
      color?: string;
      radius?: number;
      [key: string]: any;
    }>;
    edges: Array<{
      id?: string;
      source?: { id?: string; x?: number; y?: number };
      target?: { id?: string; x?: number; y?: number };
      [key: string]: any;
    }>;
  };
  options?: {
    width?: number; // default 200
    height?: number; // default 150
    showLabels?: boolean;
    highlightNodes?: string[];
    interactionMode?: '"'"'view'"'"' | '"'"'select'"'"' | '"'"'pan'"'"';
  };
}
```

#### Accessibility Attributes
- Role: `img` or `figure` with appropriate aria-label
- Aria-label: Describes what the graph shows (e.g., "Knowledge graph showing 5 entities and 3 relationships")
- Nodes: If interactive, each should be focusable with clear labels
- Color: Not sole means of conveying information
- SVG: Properly titled and described
- Keyboard navigation: Tab order for interactive elements

#### Responsive Behavior
- Mobile: Full width container, scales proportionally
- Tablet: Can be in sidebar or main content area
- Desktop: Fixed size or proportional to container
- Touch gestures: Pan/zoom if interaction mode allows
- Tooltips: Available on hover/focus for node/edge details

### ConversationThread

#### Props Interface
```typescript
interface ConversationThreadProps {
  messages: Array<{
    id?: string;
    content?: string;
    sender?: string;
    timestamp?: number; // Unix timestamp
    [key: string]: any;
  }>;
  options?: {
    showTimestamps?: boolean;
    showSender?: boolean;
    maxMessages?: number;
    groupBySender?: boolean;
  };
}
```

#### Accessibility Attributes
- Role: `region` with aria-label="Conversation thread"
- Message container: Proper semantic structure
- Sender: Clearly marked as strong/bold if visual
- Timestamps: Time elements with datetime attribute when possible
- Color contrast: Message text/background meets WCAG AA
- Keyboard navigation: Logical tab order through messages
- Screen reader: Messages announced in correct order

#### Responsive Behavior
- Mobile: Full width, messages stack vertically
- Tablet: Messages with avatars/sender info on left
- Desktop: Can have wider layout with metadata sidebar
- Message bubbles: Responsive width with max-width
- Timestamps: Visible but not intrusive
- Long messages: Wrap properly, word-break as needed

### MetricGauge

#### Props Interface
```typescript
interface MetricGaugeProps {
  value: number | null;
  options?: {
    label?: string;
    minValue?: number;
    maxValue?: number;
    formatValue?: (v: number) => string;
    showLabel?: boolean;
    showValue?: boolean;
    showTrack?: boolean;
    thresholdValues?: { warning?: number; critical?: number };
    thresholdColors?: { warning?: string; critical?: string };
    size?: number; // default 150
  };
}
```

#### Accessibility Attributes
- Role: `img` or `figure` with aria-label describing the metric
- Aria-label: Should include label, value, and status (e.g., "CPU usage: 75% - normal")
- Color: Not sole indicator of status (text/number also provided)
- SVG elements: Properly titled and described if using SVG
- Focus: Not typically focusable unless interactive
- Text contrast: Value text meets WCAG AA against background

#### Responsive Behavior
- Mobile: Full width container, scales proportionally
- Tablet: Can be in grid or flex layout
- Desktop: Fixed size or proportional to container
- Value text: Remains readable at all sizes
- Color bands: Distinguishable even at small sizes
- Label: Wraps or truncates appropriately
