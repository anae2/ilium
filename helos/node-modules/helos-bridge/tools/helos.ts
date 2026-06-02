export const HelosTools = {
  helosBoot: {
    name: "helos_boot",
    description: "Boot the Helos kernel",
    schema: { type: "object" as const, properties: {} },
    handler: async () => "Helos booted",
  },
  helosStatus: {
    name: "helos_status",
    description: "Check Helos system status",
    schema: { type: "object" as const, properties: {} },
    handler: async () => "Helos status: ready",
  },
};
