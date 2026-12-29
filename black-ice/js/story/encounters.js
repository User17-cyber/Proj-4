// Who stands where. Route points: [x, z, pause seconds, speed?, facing degrees?]
export const GROUPS = {
  gate: [
    { id: 'g1', x: 3.7, z: 45.9, yaw: -122, pose: 'warm', voice: 'gA', lampAlert: true },
    { id: 'g2', x: 1.55, z: 45.0, yaw: 80, pose: 'warm', voice: 'gB', lampAlert: true },
  ],
  yard: [
    { id: 'y1', x: 3, z: 31, voice: 'gB', lamp: true, route: [[3, 31, 3], [12, 19, 2.5], [3, 9.5, 3.5], [-9, 12, 2], [-3, 24, 1]] },
    { id: 'y2', x: -15, z: 18, voice: 'gA', lamp: true, route: [[-15, 18, 4], [-17, 30, 3], [-24, 34, 5, 1.2, 200], [-17, 30, 1], [-13, 10, 3], [-20, 8, 4, 1.2, 180]] },
  ],
  inside: [
    { id: 'i1', x: 12, z: .8, voice: 'gA', route: [[13.5, .8, 3], [2, .8, 2], [-13.5, .8, 3], [-3, .8, 1.5]] },
    { id: 'i2', x: 4.2, z: 4.6, yaw: 60, voice: 'gA', pose: 'carry' },
    { id: 'i3', x: -13, z: -7, voice: 'gB', lamp: true, route: [[-13.6, -7.5, 4], [-6.0, -9.5, 3], [-5.3, -3, 4], [-13, -2.2, 3]] },
  ],
  sweep: [
    { id: 's1', x: 0, z: 9, voice: 'gA', lamp: true, route: [[2, .8, 1], [9.5, .8, 1], [8, -3, 5], [13.5, -6, 5], [7, -4, 3], [0, .8, 4]] },
    { id: 's2', x: 1, z: 10.5, voice: 'gB', lamp: true, route: [[-4, .8, 3], [-9, .8, 3], [9.5, .8, 3], [9.2, -4, 6]] },
  ],
  tunnel: [
    { id: 't1', x: 1, z: -29.6, y: -3, voice: 'gB', lamp: true, route: [[-4.6, -33.6, 4], [6, -33.6, 4], [2, -29.6, 5]] },
    { id: 't2', x: 6, z: -45, y: -3, voice: 'gA', lamp: true, route: [[6, -47, 3], [6, -36.5, 4]] },
  ],
  field: [
    { id: 'f1', x: 4, z: -70, voice: 'gA', lamp: true, route: [[6, -71, 3], [-6, -72, 3], [-12, -79, 2], [-2, -77, 1]] },
    { id: 'f2', x: 14, z: -80, voice: 'gB', lamp: true, route: [[15, -80, 4], [6, -86, 2], [14, -93, 3]] },
    { id: 'f3', x: -12, z: -90, voice: 'gA', lamp: true, route: [[-14, -90, 3], [-4, -93, 3], [-9, -101, 3]] },
    { id: 'f4', x: 11, z: -104, yaw: 20, voice: 'gB', pose: 'warm', lampAlert: true },
  ],
};
