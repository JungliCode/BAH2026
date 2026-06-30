import React, { useEffect } from 'react';
import { driver } from 'driver.js';
import 'driver.js/dist/driver.css';

export default function LocalTourGuide() {
  useEffect(() => {
    let driverObj: any = null;

    const timer = setTimeout(() => {
      // Check if user has already seen the local tour in this session (optional, but good UX)
      if (sessionStorage.getItem('local-tour-seen')) return;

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
            element: '#tour-local-upload',
            popover: {
              title: 'Upload Custom Imagery',
              description: 'Upload any high-resolution satellite or drone image to run the Occlusion-Robust Extraction pipeline directly on it.',
              side: 'top', align: 'center'
            }
          },
          {
            element: '#tour-local-views',
            popover: {
              title: 'Graph Skeletonization',
              description: 'Toggle between your uploaded image, the extracted Road Mask, and the healed Morphological Skeleton vector graph.',
              side: 'right', align: 'start'
            }
          },
          {
            element: '#tour-local-logs',
            popover: {
              title: 'Topological Healing Logs',
              description: 'Monitor the pipeline as it extracts roads and bridges visual gaps to construct a continuous, routable graph.',
              side: 'left', align: 'start'
            }
          },
          {
            element: '#tour-local-stress-test',
            popover: {
              title: 'Node Ablation Simulation',
              description: 'Click here to identify Gatekeeper Nodes and simulate localized infrastructure failure (like floods or accidents) to see the impact.',
              side: 'left', align: 'start'
            }
          }
        ],
        onDestroyed: () => {
          sessionStorage.setItem('local-tour-seen', 'true');
        },
      });

      driverObj.drive();
    }, 500);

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
