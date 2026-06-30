import React, { useEffect } from 'react';
import { driver } from 'driver.js';
import 'driver.js/dist/driver.css';

export default function TourGuide() {
  useEffect(() => {
    let driverObj: any = null;

    const timer = setTimeout(() => {
      if (sessionStorage.getItem('global-tour-seen')) return;

      driverObj = driver({
        showProgress: true,
        animate: true,
        allowClose: true,
        doneBtnText: 'Finish',
        nextBtnText: 'Next',
        prevBtnText: 'Previous',
        overlayColor: 'rgba(0,0,0,0.7)',
        popoverClass: 'driverjs-theme',
        steps: [
          {
            element: '#tour-world-map',
            popover: {
              title: 'Occlusion-Robust Extraction',
              description: 'Select any global region and click START MODEL. The deep learning pipeline will "see through" tree canopies and shadows to extract road pixels.',
              side: 'top', align: 'start'
            }
          },
          {
            element: '#tour-emergency-routing',
            popover: {
              title: 'Route Verification',
              description: 'After the road is extracted and healed into a vector graph, use this tool to compute the shortest routable path between two points.',
              side: 'right', align: 'start'
            }
          },
          {
            element: '#tour-map-navigation',
            popover: {
              title: 'Interactive Dashboard Navigation',
              description: 'Use these coordinate inputs to quickly center the viewport on specific urban or rural regions for analysis.',
              side: 'right', align: 'start'
            }
          },
          {
            element: '#tour-resilience-index',
            popover: {
              title: 'Resilience Index & Topology',
              description: 'Track the Global Network Efficiency and Fiedler Eigenvalue to measure how structurally robust the extracted road network is.',
              side: 'right', align: 'start'
            }
          },
          {
            element: '#tour-eval-metrics',
            popover: {
              title: 'Live Model Evaluation vs OSM',
              description: 'After extraction, the system fetches real OSM road data for the same region and computes IoU, Dice Score, Connectivity Ratio, and Topological Accuracy by comparing your AI prediction against ground truth.',
              side: 'right', align: 'start'
            }
          },
          {
            element: '#tour-realtime-logs',
            popover: {
              title: 'Topological Healing Logs',
              description: 'Watch the live progress as the system applies Minimum Spanning Tree (MST) logic to bridge gaps and heal fragmented road pixels into a continuous graph.',
              side: 'left', align: 'start'
            }
          },
          {
            element: '#tour-stress-test',
            popover: {
              title: 'Simulated Stress Testing',
              description: 'Activate Node Ablation Simulation to evaluate urban vulnerability by disabling specific infrastructure points (e.g. simulating a flood).',
              side: 'left', align: 'start'
            }
          },
          {
            element: '#tour-rankings',
            popover: {
              title: 'Gatekeeper Nodes (Bottlenecks)',
              description: 'These are the top critical bottlenecks ranked by Betweenness Centrality. Click one to ablate it and instantly see the impact on routing and travel time!',
              side: 'left', align: 'start'
            }
          },
          {
            element: '#tour-tab-switch',
            popover: {
              title: 'Custom Satellite Upload',
              description: 'Switch to the Local Image Analysis tab to run this exact extraction and stress-testing pipeline on your own custom drone or Sentinel-2 imagery.',
              side: 'bottom', align: 'center'
            }
          }
        ],
        onDestroyed: () => {
          sessionStorage.setItem('global-tour-seen', 'true');
        }
      });

      driverObj.drive();
    }, 800); // Wait for map and dashboard to mount fully

    return () => {
      clearTimeout(timer);
      if (driverObj) {
        try {
          driverObj.destroy();
        } catch(e) {}
      }
    };
  }, []);

  return null;
}
