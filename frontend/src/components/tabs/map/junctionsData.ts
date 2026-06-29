export interface Junction {
  id: string;
  label: string;
  lat: number;
  lon: number;
  r: number;
  fill: string;
  bc: number;
  connectedAreas: string;
  failureImpact: string;
  status: 'Critical Bottleneck' | 'Important' | 'Moderate' | 'Safe';
}

export const JUNCTIONS: Junction[] = [
  {
    id: 'silk-board',
    label: 'Silk Board Junction',
    lat: 12.9176,
    lon: 77.6244,
    r: 11,
    fill: '#ef4444', // Red
    bc: 0.94,
    connectedAreas: 'HSR Layout, Koramangala, BTM Layout, Madivala',
    failureImpact: 'Critical gridlock across South Bengaluru; completely isolates IT corridor transit.',
    status: 'Critical Bottleneck'
  },
  {
    id: 'kr-puram',
    label: 'KR Puram Bridge',
    lat: 12.9896,
    lon: 77.6976,
    r: 10,
    fill: '#ef4444', // Red (BC > 0.8)
    bc: 0.81,
    connectedAreas: 'Whitefield, Mahadevapura, Kaggadasapura, Hoodi',
    failureImpact: 'Severs East Bengaluru connectivity; cuts off major highway entry point.',
    status: 'Critical Bottleneck'
  },
  {
    id: 'hebbal',
    label: 'Hebbal Flyover',
    lat: 13.0358,
    lon: 77.5978,
    r: 10,
    fill: '#f97316', // Orange (BC 0.6 - 0.8)
    bc: 0.76,
    connectedAreas: 'Yelahanka, RT Nagar, Manyata Tech Park, Sahakara Nagar',
    failureImpact: 'Restricts North Bengaluru access; increases airport transit times by 45+ mins.',
    status: 'Important'
  },
  {
    id: 'marathahalli',
    label: 'Marathahalli Junction',
    lat: 12.9562,
    lon: 77.7011,
    r: 9,
    fill: '#f97316', // Orange (BC 0.6 - 0.8)
    bc: 0.68,
    connectedAreas: 'Whitefield, Bellandur, HAL, Outer Ring Road',
    failureImpact: 'Major congestion along the IT corridor; disables key link to East suburbs.',
    status: 'Important'
  },
  {
    id: 'yeshwanthpur',
    label: 'Yeshwanthpur Hub',
    lat: 13.0285,
    lon: 77.5402,
    r: 8,
    fill: '#eab308', // Yellow (BC 0.4 - 0.6)
    bc: 0.55,
    connectedAreas: 'Peenya Industrial Area, Rajajinagar, Malleshwaram',
    failureImpact: 'Delays industrial transport and West transit hub operations.',
    status: 'Moderate'
  },
  {
    id: 'nayandahalli',
    label: 'Nayandahalli Junction',
    lat: 12.9404,
    lon: 77.5293,
    r: 8,
    fill: '#eab308', // Yellow (BC 0.4 - 0.6)
    bc: 0.49,
    connectedAreas: 'Vijayanagar, Kengeri, Mysore Road, Banashankari',
    failureImpact: 'Slows down Southwest corridor traffic; moderate detour times.',
    status: 'Moderate'
  },
  {
    id: 'majestic',
    label: 'Majestic / SBC Station',
    lat: 12.9766,
    lon: 77.5726,
    r: 7,
    fill: '#22c55e', // Green (BC < 0.4)
    bc: 0.35,
    connectedAreas: 'Malleshwaram, Chickpet, Rajajinagar, Gandhi Nagar',
    failureImpact: 'Central transit hub remains operational with minor local delays.',
    status: 'Safe'
  },
  {
    id: 'indiranagar',
    label: 'Indiranagar Metro',
    lat: 12.9784,
    lon: 77.6408,
    r: 7,
    fill: '#22c55e', // Green (BC < 0.4)
    bc: 0.28,
    connectedAreas: 'Domlur, Koramangala, Ulsoor, Jeevanbheemanagar',
    failureImpact: 'Minor local business district traffic diversion; low regional impact.',
    status: 'Safe'
  },
  {
    id: 'koramangala',
    label: 'Koramangala Hub',
    lat: 12.9352,
    lon: 77.6246,
    r: 7,
    fill: '#22c55e', // Green (BC < 0.4)
    bc: 0.20,
    connectedAreas: 'HSR Layout, Domlur, Ejipura, Adugodi',
    failureImpact: 'Residential traffic rerouting; negligible impact on main arteries.',
    status: 'Safe'
  },
  {
    id: 'electronic-city',
    label: 'Electronic City Tollway',
    lat: 12.8487,
    lon: 77.6606,
    r: 7,
    fill: '#22c55e', // Green (BC < 0.4)
    bc: 0.15,
    connectedAreas: 'Bommasandra, Jigani, NICE Road, Huskur',
    failureImpact: 'Local industrial bypass congestion; traffic easily absorbed by elevated tollway.',
    status: 'Safe'
  }
];
