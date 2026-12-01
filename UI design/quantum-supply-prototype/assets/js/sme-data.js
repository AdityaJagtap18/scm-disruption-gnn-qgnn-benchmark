/*
  Shared mock dataset for the Supply Chain SME workspace.
  Every SME screen reads from this single module so that selecting an
  entity (e.g. a supplier) means the same thing — and resolves to the
  same related products, plants, orders and inventory — everywhere.

  This is illustrative data for a UI/UX prototype, not a real supply
  chain. Relationships are hand-authored (not randomly generated) so
  the graphs stay narratively coherent across screens.
*/
const SMEData = (() => {

  // ---------------- Suppliers ----------------
  const suppliers = [
    { id: 'meridian', name: 'Meridian Castings', tier: 1, region: 'North America', category: 'Metals & Castings', risk: 0.87, criticality: 'High', leadTimeDays: 24, spend: 2.1 },
    { id: 'tidewater', name: 'Tidewater Polymers', tier: 1, region: 'North America', category: 'Polymers', risk: 0.81, criticality: 'High', leadTimeDays: 18, spend: 1.4 },
    { id: 'unioncircuit', name: 'Union Circuit Co.', tier: 2, region: 'Asia Pacific', category: 'Electronics', risk: 0.63, criticality: 'Medium', leadTimeDays: 31, spend: 0.9 },
    { id: 'northbridge', name: 'Northbridge Alloys', tier: 1, region: 'Europe', category: 'Metals', risk: 0.58, criticality: 'Medium', leadTimeDays: 21, spend: 1.1 },
    { id: 'cascade', name: 'Cascade Fasteners', tier: 2, region: 'North America', category: 'Hardware', risk: 0.22, criticality: 'Low', leadTimeDays: 9, spend: 0.3 },
    { id: 'delta', name: 'Delta Precision', tier: 2, region: 'Europe', category: 'Precision Machining', risk: 0.19, criticality: 'Low', leadTimeDays: 14, spend: 0.5 },
    { id: 'omicron', name: 'Omicron Metals', tier: 2, region: 'Asia Pacific', category: 'Raw Metals', risk: 0.74, criticality: 'High', leadTimeDays: 35, spend: 0.8 },
    { id: 'silverline', name: 'Silverline Chemicals', tier: 1, region: 'Europe', category: 'Chemicals & Coatings', risk: 0.45, criticality: 'Medium', leadTimeDays: 16, spend: 0.6 },
    { id: 'pacificrim', name: 'Pacific Rim Electronics', tier: 2, region: 'Asia Pacific', category: 'Electronics', risk: 0.52, criticality: 'Medium', leadTimeDays: 28, spend: 1.0 },
    { id: 'nordic', name: 'Nordic Composites', tier: 1, region: 'Europe', category: 'Composites', risk: 0.33, criticality: 'Low', leadTimeDays: 19, spend: 0.7 },
    { id: 'highland', name: 'Highland Forge', tier: 2, region: 'North America', category: 'Metals', risk: 0.28, criticality: 'Low', leadTimeDays: 12, spend: 0.4 },
    { id: 'kestrel', name: 'Kestrel Microsystems', tier: 1, region: 'Asia Pacific', category: 'Electronics', risk: 0.69, criticality: 'High', leadTimeDays: 33, spend: 1.3 },
    { id: 'redwood', name: 'Redwood Rubber Co.', tier: 2, region: 'North America', category: 'Polymers', risk: 0.40, criticality: 'Medium', leadTimeDays: 13, spend: 0.5 },
  ];

  // Supplier -> supplier upstream dependency (e.g. Meridian buys raw steel from Omicron)
  const supplierUpstream = [
    { supplier: 'meridian', upstream: 'omicron', material: 'Raw steel coil' },
  ];

  // ---------------- Components / materials (each produced by one supplier) ----------------
  const components = [
    { id: 'RM-2201', name: 'Cast Housing Stock', type: 'Raw material', supplierId: 'meridian' },
    { id: 'RM-2305', name: 'Alloy Billet', type: 'Raw material', supplierId: 'meridian' },
    { id: 'CP-0987', name: 'Polymer Seal', type: 'Component', supplierId: 'tidewater' },
    { id: 'CP-1140', name: 'Circuit Board', type: 'Component', supplierId: 'unioncircuit' },
    { id: 'CP-3321', name: 'Forged Bracket', type: 'Component', supplierId: 'northbridge' },
    { id: 'CP-2020', name: 'Hardware Bracket', type: 'Component', supplierId: 'cascade' },
    { id: 'CP-3030', name: 'Precision Shaft', type: 'Component', supplierId: 'delta' },
    { id: 'CP-4410', name: 'Raw Steel Coil', type: 'Raw material', supplierId: 'omicron' },
    { id: 'CP-8810', name: 'Protective Coating', type: 'Component', supplierId: 'silverline' },
    { id: 'CP-5560', name: 'Sensor Chip', type: 'Component', supplierId: 'pacificrim' },
    { id: 'CP-9900', name: 'Composite Panel', type: 'Component', supplierId: 'nordic' },
    { id: 'CP-1010', name: 'Forged Pin', type: 'Component', supplierId: 'highland' },
    { id: 'CP-6650', name: 'Microcontroller', type: 'Component', supplierId: 'kestrel' },
    { id: 'CP-7720', name: 'Rubber Gasket', type: 'Component', supplierId: 'redwood' },
  ];

  // ---------------- Products (finished goods) — BOM = component id list ----------------
  const products = [
    { id: 'FG-5502', name: 'Valve Controller Assembly', bom: ['RM-2305', 'CP-1140', 'CP-6650', 'CP-7720'] },
    { id: 'FG-5511', name: 'Access Panel Kit', bom: ['RM-2201', 'CP-3321', 'CP-9900', 'CP-2020'] },
    { id: 'FG-6010', name: 'Pressure Sensor Module', bom: ['CP-5560', 'CP-6650', 'CP-8810'] },
    { id: 'FG-6020', name: 'Precision Gearbox', bom: ['CP-3030', 'CP-1010', 'CP-7720'] },
    { id: 'FG-6030', name: 'Industrial Pump Assembly', bom: ['RM-2201', 'CP-0987', 'CP-2020', 'CP-7720'] },
  ];

  // ---------------- Plants ----------------
  const plants = [
    { id: 'PL-04', name: 'Plant 04 — Ohio', region: 'North America', utilization: 0.88, products: ['FG-5502', 'FG-6030'] },
    { id: 'PL-07', name: 'Plant 07 — Monterrey', region: 'North America', utilization: 0.74, products: ['FG-6020', 'FG-5511'] },
    { id: 'PL-11', name: 'Plant 11 — Katowice', region: 'Europe', utilization: 0.91, products: ['FG-5511', 'FG-5502'] },
    { id: 'PL-14', name: 'Plant 14 — Penang', region: 'Asia Pacific', utilization: 0.67, products: ['FG-6010', 'FG-6020'] },
    { id: 'PL-09', name: 'Plant 09 — Shenzhen', region: 'Asia Pacific', utilization: 0.79, products: ['FG-6010', 'FG-6030'] },
  ];

  // ---------------- Purchase orders ----------------
  const orders = [
    { id: 'PO-88213', supplierId: 'meridian', code: 'RM-2201', destination: 'PL-04', qty: 12000, due: 'Dec 4', status: 'at-risk' },
    { id: 'PO-88214', supplierId: 'tidewater', code: 'CP-0987', destination: 'PL-04', qty: 6500, due: 'Dec 6', status: 'at-risk' },
    { id: 'PO-88201', supplierId: 'cascade', code: 'CP-2020', destination: 'PL-07', qty: 20000, due: 'Dec 9', status: 'on-track' },
    { id: 'PO-88190', supplierId: 'unioncircuit', code: 'CP-1140', destination: 'PL-11', qty: 9200, due: 'Dec 11', status: 'delayed' },
    { id: 'PO-88175', supplierId: 'northbridge', code: 'CP-3321', destination: 'PL-11', qty: 4100, due: 'Dec 2', status: 'delivered' },
    { id: 'PO-88220', supplierId: 'omicron', code: 'CP-4410', destination: 'meridian', qty: 30000, due: 'Dec 3', status: 'at-risk', internal: true },
    { id: 'PO-88221', supplierId: 'silverline', code: 'CP-8810', destination: 'PL-14', qty: 3000, due: 'Dec 8', status: 'on-track' },
    { id: 'PO-88222', supplierId: 'pacificrim', code: 'CP-5560', destination: 'PL-14', qty: 15000, due: 'Dec 5', status: 'at-risk' },
    { id: 'PO-88223', supplierId: 'nordic', code: 'CP-9900', destination: 'PL-11', qty: 2200, due: 'Dec 13', status: 'on-track' },
    { id: 'PO-88224', supplierId: 'highland', code: 'CP-1010', destination: 'PL-07', qty: 5000, due: 'Dec 7', status: 'on-track' },
    { id: 'PO-88225', supplierId: 'kestrel', code: 'CP-6650', destination: 'PL-09', qty: 18000, due: 'Dec 6', status: 'at-risk' },
    { id: 'PO-88226', supplierId: 'redwood', code: 'CP-7720', destination: 'PL-09', qty: 22000, due: 'Dec 10', status: 'on-track' },
    { id: 'PO-88227', supplierId: 'delta', code: 'CP-3030', destination: 'PL-07', qty: 3100, due: 'Dec 12', status: 'on-track' },
  ];

  // ---------------- Inventory (one record per component + product code) ----------------
  const inventorySeed = {
    'RM-2201': { onHand: 4200, dos: 11 }, 'RM-2305': { onHand: 210, dos: 4 },
    'CP-0987': { onHand: 980, dos: 8 }, 'CP-1140': { onHand: 3400, dos: 34 },
    'CP-3321': { onHand: 1500, dos: 22 }, 'CP-2020': { onHand: 9100, dos: 46 },
    'CP-3030': { onHand: 640, dos: 18 }, 'CP-4410': { onHand: 1200, dos: 6 },
    'CP-8810': { onHand: 2600, dos: 29 }, 'CP-5560': { onHand: 820, dos: 7 },
    'CP-9900': { onHand: 1950, dos: 25 }, 'CP-1010': { onHand: 3100, dos: 33 },
    'CP-6650': { onHand: 760, dos: 5 }, 'CP-7720': { onHand: 4400, dos: 40 },
    'FG-5502': { onHand: 1120, dos: 19 }, 'FG-5511': { onHand: 690, dos: 13 },
    'FG-6010': { onHand: 410, dos: 6 }, 'FG-6020': { onHand: 980, dos: 21 },
    'FG-6030': { onHand: 7600, dos: 52 },
  };

  // ---------------- Lookups ----------------
  const byId = (arr) => Object.fromEntries(arr.map((x) => [x.id, x]));
  const supplierById = byId(suppliers);
  const componentById = byId(components);
  const productById = byId(products);
  const plantById = byId(plants);

  function componentsForSupplier(supplierId) {
    return components.filter((c) => c.supplierId === supplierId);
  }
  function productsUsingComponent(componentId) {
    return products.filter((p) => p.bom.includes(componentId));
  }
  function plantsBuildingProduct(productId) {
    return plants.filter((p) => p.products.includes(productId));
  }
  function ordersForCode(code) {
    return orders.filter((o) => o.code === code);
  }
  function inventoryForCode(code) {
    return inventorySeed[code] ? { code, ...inventorySeed[code] } : null;
  }
  function upstreamOf(supplierId) {
    return supplierUpstream.filter((e) => e.supplier === supplierId).map((e) => supplierById[e.upstream]);
  }
  function downstreamSuppliersOf(supplierId) {
    return supplierUpstream.filter((e) => e.upstream === supplierId).map((e) => supplierById[e.supplier]);
  }

  /** Full downstream impact of a supplier: components -> products -> plants -> orders -> inventory. */
  function downstreamImpact(supplierId) {
    const comps = componentsForSupplier(supplierId);
    const compIds = comps.map((c) => c.id);
    const prods = products.filter((p) => p.bom.some((b) => compIds.includes(b)));
    const prodIds = prods.map((p) => p.id);
    const plantsAffected = plants.filter((p) => p.products.some((pid) => prodIds.includes(pid)));
    const allCodes = [...compIds, ...prodIds];
    const ordersAffected = orders.filter((o) => allCodes.includes(o.code));
    const inventoryAffected = allCodes.map((c) => inventoryForCode(c)).filter(Boolean);
    // include any downstream suppliers that depend on this one as an upstream source
    const dependentSuppliers = downstreamSuppliersOf(supplierId);
    return { components: comps, products: prods, plants: plantsAffected, orders: ordersAffected, inventory: inventoryAffected, dependentSuppliers };
  }

  function supplierExplainability(supplierId) {
    const s = supplierById[supplierId];
    const impact = downstreamImpact(supplierId);
    const upstream = upstreamOf(supplierId);
    return {
      supplier: s,
      predictedRisk: s.risk,
      businessCriticality: s.criticality,
      upstreamContributors: upstream,
      downstreamExposure: impact,
      affectedProducts: impact.products,
      affectedPlants: impact.plants,
      atRiskOrders: impact.orders.filter((o) => o.status === 'at-risk' || o.status === 'delayed'),
      inventoryExposure: impact.inventory,
    };
  }

  function tierLabel(tier) { return tier === 1 ? 'Tier-1' : tier === 2 ? 'Tier-2' : 'Tier-3'; }
  function riskLevel(r) { return r >= 0.7 ? 'high' : r >= 0.45 ? 'medium' : 'low'; }
  function riskBadgeClass(r) { const l = riskLevel(r); return l === 'high' ? 'badge-danger' : l === 'medium' ? 'badge-warning' : 'badge-success'; }

  // ---------------- Cross-view entity context (URL query param) ----------------
  function getContextSupplierId() {
    const params = new URLSearchParams(window.location.search);
    return params.get('supplier');
  }
  function linkToSupplier(page, supplierId) {
    return `${page}?supplier=${encodeURIComponent(supplierId)}`;
  }

  return {
    suppliers, components, products, plants, orders,
    supplierById, componentById, productById, plantById,
    componentsForSupplier, productsUsingComponent, plantsBuildingProduct, ordersForCode, inventoryForCode,
    upstreamOf, downstreamSuppliersOf, downstreamImpact, supplierExplainability,
    tierLabel, riskLevel, riskBadgeClass,
    getContextSupplierId, linkToSupplier,
  };
})();
