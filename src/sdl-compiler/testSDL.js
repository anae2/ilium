/**
 * Test SDL document for verifying the SDL compiler
 * 
 * This is a sample SDL document that can be used to test the compiler.
 */

const testSDL = {
  version: "1.0",
  metadata: {
    title: "Test Surface",
    description: "A test surface to verify the SDL compiler works",
    tags: ["test", "demo"],
    author: "SDL Compiler Test",
    created: "2026-05-31T02:00:00Z",
    modified: "2026-05-31T02:00:00Z"
  },
  components: [
    {
      id: "title-1",
      component: "EntityCard",
      props: {
        entity: {
          name: "Test Entity",
          type: "test",
          summary: "This is a test entity for the SDL compiler",
          facts: [
            "Fact 1: This is a test fact",
            "Fact 2: Another test fact"
          ]
        }
      }
    },
    {
      id: "list-1",
      component: "FactList",
      props: {
        facts: [
          { content: "Fact A", timestamp: Date.now() / 1000 },
          { content: "Fact B", timestamp: (Date.now() - 10000) / 1000 }
        ],
        options: {
          searchTerm: "",
          sortBy: "recent",
          showTags: false,
          maxFacts: 10
        }
      }
    },
    {
      id: "chart-1",
      component: "GraphMiniView",
      props: {
        data: {
          nodes: [
            { id: "n1", label: "Node 1", type: "person", x: 100, y: 100 },
            { id: "n2", label: "Node 2", type: "organization", x: 200, y: 200 }
          ],
          edges: [
            { source: { id: "n1" }, target: { id: "n2" } }
          ]
        },
        options: {
          width: 300,
          height: 200,
          showLabels: true,
          interactionMode: "view"
        }
      }
    }
  ],
  layout: {
    type: "fluid"
  },
  styles: {
    theme: "light",
    colorScheme: {
      primary: "#3f51b5",
      secondary: "#f50057"
    },
    typography: {
      baseFontSize: "16px"
    },
    spacing: {
      unit: "8px"
    }
  },
  interactions: [
    {
      event: "onMount",
      handler: {
        type: "callFunction",
        payload: {
          functionName: "initTestSurface"
        }
      }
    }
  ]
};

module.exports = { testSDL };
