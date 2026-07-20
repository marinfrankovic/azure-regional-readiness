import type { RegionInfo, ResourceGroupInfo } from './types';

interface RegionCoordinate {
  latitude: number;
  longitude: number;
}

const regionCoordinates: Record<string, RegionCoordinate> = {
  australiacentral: { latitude: -35.3075, longitude: 149.1244 },
  australiacentral2: { latitude: -35.3075, longitude: 149.1244 },
  australiaeast: { latitude: -33.8688, longitude: 151.2093 },
  australiasoutheast: { latitude: -37.8136, longitude: 144.9631 },
  brazilsouth: { latitude: -23.5505, longitude: -46.6333 },
  brazilsoutheast: { latitude: -22.9068, longitude: -43.1729 },
  canadacentral: { latitude: 43.6532, longitude: -79.3832 },
  canadaeast: { latitude: 46.8139, longitude: -71.208 },
  centralindia: { latitude: 18.5204, longitude: 73.8567 },
  centralus: { latitude: 41.5908, longitude: -93.6208 },
  centraluseuap: { latitude: 41.5908, longitude: -93.6208 },
  eastasia: { latitude: 22.3193, longitude: 114.1694 },
  eastus: { latitude: 37.3719, longitude: -79.8164 },
  eastus2: { latitude: 36.6681, longitude: -78.3889 },
  eastus2euap: { latitude: 36.6681, longitude: -78.3889 },
  francecentral: { latitude: 46.3772, longitude: 2.373 },
  francesouth: { latitude: 43.6108, longitude: 3.8767 },
  germanynorth: { latitude: 53.5511, longitude: 9.9937 },
  germanywestcentral: { latitude: 50.1109, longitude: 8.6821 },
  israelcentral: { latitude: 32.0853, longitude: 34.7818 },
  italynorth: { latitude: 45.4642, longitude: 9.19 },
  japaneast: { latitude: 35.6762, longitude: 139.6503 },
  japanwest: { latitude: 34.6937, longitude: 135.5023 },
  jioindiacentral: { latitude: 18.5204, longitude: 73.8567 },
  jioindiawest: { latitude: 19.076, longitude: 72.8777 },
  koreacentral: { latitude: 37.5665, longitude: 126.978 },
  koreasouth: { latitude: 35.1796, longitude: 129.0756 },
  malaysiasouth: { latitude: 1.4927, longitude: 103.7414 },
  mexicocentral: { latitude: 20.5888, longitude: -100.3899 },
  newzealandnorth: { latitude: -36.8509, longitude: 174.7645 },
  northcentralus: { latitude: 41.8781, longitude: -87.6298 },
  northeurope: { latitude: 53.3498, longitude: -6.2603 },
  norwayeast: { latitude: 59.9139, longitude: 10.7522 },
  norwaywest: { latitude: 58.969, longitude: 5.7331 },
  polandcentral: { latitude: 52.2297, longitude: 21.0122 },
  qatarcentral: { latitude: 25.2854, longitude: 51.531 },
  southafricanorth: { latitude: -25.7479, longitude: 28.2293 },
  southafricawest: { latitude: -33.9249, longitude: 18.4241 },
  southcentralus: { latitude: 29.4167, longitude: -98.5 },
  southeastasia: { latitude: 1.3521, longitude: 103.8198 },
  southindia: { latitude: 12.9716, longitude: 77.5946 },
  spaincentral: { latitude: 40.4168, longitude: -3.7038 },
  swedencentral: { latitude: 60.6749, longitude: 17.1413 },
  swedensouth: { latitude: 55.605, longitude: 13.0038 },
  switzerlandnorth: { latitude: 47.3769, longitude: 8.5417 },
  switzerlandwest: { latitude: 46.2044, longitude: 6.1432 },
  uaecentral: { latitude: 24.4539, longitude: 54.3773 },
  uaenorth: { latitude: 25.2048, longitude: 55.2708 },
  uksouth: { latitude: 51.5074, longitude: -0.1278 },
  ukwest: { latitude: 53.4084, longitude: -2.9916 },
  westcentralus: { latitude: 40.89, longitude: -110.234 },
  westeurope: { latitude: 52.3676, longitude: 4.9041 },
  westindia: { latitude: 19.076, longitude: 72.8777 },
  westus: { latitude: 37.7749, longitude: -122.4194 },
  westus2: { latitude: 47.6062, longitude: -122.3321 },
  westus3: { latitude: 33.4484, longitude: -112.074 },
};

export interface RegionLatencyEstimate {
  regionName: string;
  estimatedMs?: number;
  rank?: number;
  rankLabel?: string;
}

function normalizeRegion(name?: string) {
  return (name || '').replace(/\s+/g, '').toLowerCase();
}

function toRadians(value: number) {
  return value * Math.PI / 180;
}

function distanceKm(left: RegionCoordinate, right: RegionCoordinate) {
  const earthRadiusKm = 6371;
  const dLat = toRadians(right.latitude - left.latitude);
  const dLon = toRadians(right.longitude - left.longitude);
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(toRadians(left.latitude)) * Math.cos(toRadians(right.latitude)) * Math.sin(dLon / 2) ** 2;
  return earthRadiusKm * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

export function selectedSourceRegions(resourceGroups: ResourceGroupInfo[], selectedGroups: string[]) {
  const selected = new Set(selectedGroups);
  return Array.from(new Set(resourceGroups
    .filter(group => selected.has(group.name))
    .map(group => normalizeRegion(group.location))
    .filter(region => region && regionCoordinates[region])));
}

export function sourceRegionLabel(sourceRegions: string[]) {
  if (sourceRegions.length === 0) return 'unknown source';
  if (sourceRegions.length === 1) return sourceRegions[0];
  return `${sourceRegions.length} selected source regions`;
}

export function estimateLatencyMs(targetRegion: string, sourceRegions: string[]) {
  const target = regionCoordinates[normalizeRegion(targetRegion)];
  const sources = sourceRegions.map(region => regionCoordinates[normalizeRegion(region)]).filter(Boolean);
  if (!target || sources.length === 0) return undefined;
  const averageDistance = sources.reduce((sum, source) => sum + distanceKm(source, target), 0) / sources.length;
  return Math.max(2, Math.round(averageDistance / 180 + 2));
}

export function latencyRankings(regions: RegionInfo[], sourceRegions: string[]): Map<string, RegionLatencyEstimate> {
  const estimates = regions.map(region => ({ regionName: region.name, estimatedMs: estimateLatencyMs(region.name, sourceRegions) }));
  const known = estimates
    .filter((item): item is { regionName: string; estimatedMs: number } => typeof item.estimatedMs === 'number')
    .sort((left, right) => left.estimatedMs - right.estimatedMs || left.regionName.localeCompare(right.regionName));
  const slowestMs = known.at(-1)?.estimatedMs;
  const map = new Map<string, RegionLatencyEstimate>();
  known.forEach((item, index) => {
    const rank = index + 1;
    map.set(item.regionName, {
      ...item,
      rank,
      rankLabel: rank === 1 ? 'Fastest in group' : item.estimatedMs === slowestMs ? 'Slowest in group' : `#${rank}`,
    });
  });
  estimates.filter(item => typeof item.estimatedMs !== 'number').forEach(item => map.set(item.regionName, item));
  return map;
}

export function sortRegionsByLatency(regions: RegionInfo[], sourceRegions: string[]) {
  const rankings = latencyRankings(regions, sourceRegions);
  return [...regions].sort((left, right) => {
    const leftEstimate = rankings.get(left.name)?.estimatedMs;
    const rightEstimate = rankings.get(right.name)?.estimatedMs;
    if (typeof leftEstimate === 'number' && typeof rightEstimate === 'number') return leftEstimate - rightEstimate || left.display_name.localeCompare(right.display_name);
    if (typeof leftEstimate === 'number') return -1;
    if (typeof rightEstimate === 'number') return 1;
    return left.display_name.localeCompare(right.display_name);
  });
}
