// All dialogue, documents and mission text. No logic here: the director decides when things are used.
// Line: [speaker, text, how it is heard]. via: 'radio' | 'room' | 'pa' | 'tape' | 'near'

export const SPEAKERS = {
  pell: { name: 'HEARTH', color: '#d9b779' },
  sayer: { name: 'SAYER', color: '#cfd8dc' },
  quen: { name: 'QUENNELL', color: '#e39a6b' },
  tavik: { name: 'TAVIK', color: '#9fb6c9' },
  gA: { name: 'SOLDIER', color: '#9aa7ad' }, gB: { name: 'SOLDIER', color: '#9aa7ad' },
  sys: { name: 'RELAY', color: '#8fd3b0' },
};

export const LINES = {
  in1: ['pell', 'Lark, this is Hearth. Halyard has been off the air for thirty-one hours. Fourteen people, and not one of them has called home.', 'radio'],
  in2: ['pell', 'A Union recovery team crossed the Hollow Line ahead of you. Officially, neither of you is there.', 'radio'],
  in3: ['pell', 'Find Doctor Quennell. Find out what she heard. Be off the plateau by six.', 'radio'],
  in4: ['sayer', 'And if she doesn’t want to be found?', 'near'],
  in5: ['pell', 'Then be persuasive. Hearth out.', 'radio'],
  ap1: ['sayer', 'One of ours. Engine’s cold. They left in a hurry, but they took their coats.', 'near'],
  ev1: ['sayer', 'An evacuation order. From our own office. Pell never mentioned one.', 'near'],
  ev2: ['pell', 'Because there wasn’t one, Lark. Someone forged it.', 'radio'],
  gt1: ['gA', 'Six hours of wind, and for what? An empty house.', 'room'],
  gt2: ['gB', 'The Captain says the woman is still inside. He says she talks to machines.', 'room'],
  gt3: ['gA', 'My daughter turns four today. She thinks I am counting seals.', 'room'],
  gt4: ['gB', 'Then count seals. Quietly.', 'room'],
  sp1: ['sayer', 'Two at the gate. The fence has come down further west. No one has to notice me.', 'near'],
  ml1: ['sayer', 'Maglock. No power, no way in. The generator shed is west, over by the fuel tanks.', 'near'],
  pw1: ['pell', 'We see Halyard drawing current. So will they. Move.', 'radio'],
  pw2: ['gB', 'Lights! Who has turned on the lights?', 'room'],
  dr1: ['sayer', 'Coats gone, boots gone, tea still on the table. Nobody was dragged out of here.', 'near'],
  lg1: ['sayer', 'Eleven tracks at four seventeen. Then nothing. Then eleven again. She changed the comms room code to match.', 'near'],
  di1: ['sayer', 'Hearth. Directive nine slash eighty-three. Your name is on it.', 'near'],
  di2: ['pell', 'Then you understand why I need you to be discreet.', 'radio'],
  un1: ['sayer', 'Tavik’s orders. Bring back the recording, before his own command decides it is real. He’s frightened of the same thing she is.', 'near'],
  nt1: ['sayer', 'A child’s drawing, and a note about tinned peaches. Fourteen people lived here.', 'near'],
  tp1: ['quen', 'This is Marta Quennell, Halyard Station, ninth of November. If you are hearing this, I’ve sent everyone home, and I have lied to do it.', 'tape'],
  tp2: ['quen', 'Eleven tracks. They look like missiles. They are not. They’re our own exercise traffic, bent back off a layer of cold air so still, and so smooth, that the radar can’t see it. We call it black ice.', 'tape'],
  tp3: ['quen', 'The Union sees the same ghosts from the other side. At six the exercise goes live again. Both of us will look up at the same moment, and both of us will believe it.', 'tape'],
  q1: ['quen', 'Don’t shoot. Please. I’ve been living on tinned peaches for two days.', 'room'],
  q2: ['sayer', 'Doctor Quennell. Home says you went silent.', 'near'],
  q3: ['quen', 'Home wrote the directive. They know the tracks are false. They want to watch the other side flinch.', 'room'],
  q4: ['quen', 'The main feed is cut. I did that. But there’s a backup transmitter in Relay Hut Two, by the lake.', 'room'],
  q5: ['quen', 'Take the tape. I’ll go ahead through the service tunnel; I know where the ice is rotten.', 'room'],
  pa1: ['tavik', 'Station team, this is Captain Tavik. The lights are on because someone turned them on. Close the doors. Nobody fires at the doctor.', 'pa'],
  pe1: ['pell', 'Lark, the tape comes to me, and only to me. The doctor too. That isn’t a request.', 'radio'],
  tn1: ['sayer', 'Forty years of cable down here, and all of it listening.', 'near'],
  hf1: ['quen', 'I’m at the hut. Stove’s lit. Follow the cable stakes, keep the red lamps on your left.', 'radio'],
  tm1: ['pell', 'Four minutes, Lark. Whatever she’s told you, bring it home.', 'radio'],
  tm2: ['quen', 'Two minutes to the exercise. Please hurry.', 'radio'],
  h1: ['quen', 'You made it. The set is warm. It’ll carry on every band, both sides of the line.', 'room'],
  h2: ['quen', 'Once it’s sent, neither of us goes home. You know that.', 'room'],
  tvK1: ['tavik', 'I counted my people on the way here. Most of them were sleeping, or sore, or lost. You could have done otherwise.', 'room'],
  tvK2: ['tavik', 'So. I will put my weapon on this table, and we will talk like people who have to live next to each other.', 'room'],
  tvB1: ['tavik', 'Some of my people do not answer their radios. I will not shake your hand.', 'room'],
  tvB2: ['tavik', 'But I will listen for one minute, because she asked me to.', 'room'],
  ch1: ['pell', 'Lark. Put the tape in the fire. No tape, no question. I can still bring you home.', 'radio'],
  ch2: ['quen', 'It’s your hand on it. I’ve done all the lying I can do.', 'room'],
  eA1: ['quen', 'All stations, both sides. This is Halyard, in clear. The eleven tracks are false. I repeat, the tracks are false. They are our own voices coming back.', 'room'],
  eA2: ['sys', 'Exercise suspended. All posts, exercise suspended.', 'radio'],
  eA3: ['pell', 'You’ve ended your career, Lark. And mine. I hope she was right.', 'radio'],
  eB1: ['sayer', 'Hearth, Lark. The tape is gone. We’re coming out.', 'near'],
  eB2: ['pell', 'Good. You did what was asked of you. Try to sleep.', 'radio'],
  eB3: ['quen', 'Listen to it. You can hear them believing it.', 'room'],
  eC1: ['tavik', 'This is Captain Yoren Tavik, Tarsk Union, speaking beside an officer of the Aldmere Compact.', 'room'],
  eC2: ['sayer', 'We have one recording and we are both listening to it. There is nothing in the sky.', 'near'],
  eC3: ['tavik', 'Nothing but weather.', 'room'],
  eC4: ['sys', 'Tarsk northern command. Confirmed. Standing down.', 'radio'],
  // soldiers' short calls
  b_see1: ['gA', 'There! By the light!', 'room'], b_see2: ['gB', 'Contact! Take cover!', 'room'], b_see3: ['gA', 'Stop where you are!', 'room'],
  b_hm1: ['gA', 'Hm? Who is there?', 'room'], b_hm2: ['gB', 'Did you hear that?', 'room'], b_go1: ['gB', 'I will look.', 'room'],
  b_lost1: ['gA', 'Lost them. Search the area.', 'room'], b_lost2: ['gB', 'Where did they go?', 'room'], b_nil1: ['gA', 'Nothing. Only wind.', 'room'], b_nil2: ['gB', 'Back to your post.', 'room'],
  b_rel1: ['gA', 'Reloading!', 'room'], b_down1: ['gB', 'Man down! Man down!', 'room'], b_flank1: ['gB', 'Moving! Cover me!', 'room'], b_body1: ['gA', 'Hey. Hey! Wake up!', 'room'],
  idle1: ['gB', 'If I write home about this place, nobody will believe the quiet.', 'room'], idle2: ['gA', 'They left soup on the stove. Who leaves soup?', 'room'],
};

export const DOCS = {
  evac: { title: 'Evacuation order', art: 'letterhead', from: 'OFFICE NINE · ALDMERE COMPACT', body: ['8 NOV 1983 · 21:10 · PRIORITY', 'All personnel of HALYARD STATION will withdraw to Corrin Depot by the southern road before midnight.', 'Leave equipment as it stands. Do not transmit. Do not wait for relief.', '**Signed for the Director: H. PELL**'], hand: 'The signature is traced. You can see where the pen stopped to think.', line: ['ev1', 'ev2'], evidence: 'Forged evacuation order' },
  log: { title: 'Duty log, operations', art: 'log', from: 'HALYARD · WATCH BOOK 31', body: ['04:17  Eleven tracks, bearing 071. Speed and height as missiles. Supervisor woken.', '04:29  Tracks gone. No impact, no debris, no anything.', '05:58  Eleven tracks again. Same eleven. Same order. M.Q. says: “Count them against our own exercise.”', '06:20  They match. We are watching ourselves.', '21:30  M.Q. has the watch. Comms room code is now the minute we first saw them.'], hand: 'Underlined twice, in different ink: comms door 0417', line: ['lg1'], evidence: 'Watch log: eleven matching tracks', code: '0417' },
  directive: { title: 'Directive 9/83', art: 'secret', from: 'OFFICE NINE · EYES OF ADDRESSEE ONLY', body: ['1. The anomaly reported by HALYARD is assessed as atmospheric. It is false.', '2. It will NOT be corrected on any channel.', '3. The opposing side will receive the same picture during Exercise COLD LANTERN, 9 November, 06:00.', '4. Their response is of exceptional interest. Observe the response.', '**H. PELL, Head of Section**'], hand: 'In the margin, small and furious: “And if they respond?”', line: ['di1', 'di2'], evidence: 'Directive 9/83: Hearth knew' },
  union: { title: 'Field order, Tarsk Union', art: 'union', from: 'NORTHERN COMMAND · TO CAPT. Y. TAVIK', body: ['You will cross the Line and secure the recording made at the enemy station.', 'Our own radars show eleven tracks. Command is divided. Some wish to answer them.', 'If the recording proves the tracks are false, it must reach me before 06:00. If it does not, God help the men beside the switches.', 'The scientist is not to be harmed. We may need her to be believed.'], hand: 'Below, in pencil: channel 4, call for “Counting House”.', line: ['un1'], evidence: 'Tavik’s orders and call sign' },
  note: { title: 'Note on a locker', art: 'hand', from: '', body: ['Marta,', 'Tomas drew you the station. He says the round building is the moon and it got tired.', 'You owe the mess four tins of peaches. Don’t think I haven’t counted.', 'Come down with us tonight. Whatever it is can wait until morning.', 'Ilse'], hand: '', line: ['nt1'], evidence: 'Ilse’s note' },
  quen: { title: 'Quennell’s notebook', art: 'hand', from: '', body: ['If I tell Home, they file it. If I tell the other side, they think it’s a trick.', 'If I say nothing, two frightened rooms full of decent people look at eleven dots.', 'It has to be said out loud, to everyone, at once. Or by two voices that have no reason to agree.'], hand: '', line: [], evidence: 'Quennell’s notebook' },
};

export const OBJECTIVES = {
  approach: ['Reach Halyard Station', 'Follow the road north. The compound is past the tree line.'],
  gate: ['Get inside the compound', 'Through the gate, or through the broken fence to the west.'],
  door: ['Enter the main building', 'The front entrance is at the end of the yard.'],
  power: ['Restore the generator', 'The generator shed is on the west side, by the fuel tanks.'],
  inside: ['Enter the main building', 'The maglock should have current now.'],
  log: ['Find the comms room code', 'Operations keeps the duty log. Look on the plotting table.'],
  comms: ['Open the comms room', 'East end of the corridor. The door has a keypad.'],
  tape: ['Play the recording', 'There is a reel still threaded on the recorder.'],
  quen: ['Hear Quennell out', ''],
  tunnel: ['Take the service tunnel', 'Through the cable vault, west of the comms room.'],
  hut: ['Reach Relay Hut Two', 'Follow the cable stakes across the antenna field.'],
  choice: ['Decide what happens to the tape', 'Transmitter, stove, or the captain at the door.'],
};

export const CHOICES = {
  A: { label: 'Broadcast in clear', hint: 'Every band, both sides. Neither of you goes home.' },
  B: { label: 'Burn the tape', hint: 'Do as Hearth asks. Let them believe what they see.' },
  C: { label: 'Call together, with Tavik', hint: 'Two voices that have no reason to agree.', lockForce: 'Tavik will not speak beside you. Too many of his people are down.', lockProof: 'You don’t know who he would call. His orders might have said.' },
};

export const ENDINGS = {
  A: { title: 'In Clear', tone: 'dawn', cards: ['At 05:59 a voice nobody had cleared told two governments the same true thing.', 'The exercise was suspended. Eleven tracks appeared on schedule. Nobody answered them.', 'Dr. Marta Quennell and an officer known as Lark were charged by their own side, and looked for by the other. Neither was found.', 'On the Korvu Shelf, the layer broke up by noon. It had only ever been weather.'] },
  B: { title: 'Black Ice', tone: 'night', cards: ['At 06:00 eleven tracks appeared on both sides of the Hollow Line.', 'Bombers were rolled out. Silos were opened. For nineteen minutes, very tired people looked at eleven dots and waited to be told.', 'It held. The report called it a success. The response was of exceptional interest.', 'Captain Tavik was blamed for the missing recording. Dr. Quennell never worked again. The layer forms most winters.'] },
  C: { title: 'Two Keys', tone: 'dawn', cards: ['At 05:59 two officers who had spent the night hunting each other read from the same sheet of paper.', 'Both commands heard their own man vouch for the enemy’s. Both stood down.', 'There was no treaty. There was a telephone line, laid the next spring between two huts on the Korvu Shelf, tested every morning at six.', 'The first caller always asks about the weather.'] },
};
export const FAILS = { shot: 'You were shot down in the snow. The recording stayed where it was.', time: 'Six o’clock. Eleven tracks. Nobody was there to say what they were.', cold: '' };
export const HINTS = {
  move: '{fwd} {left} {back} {right} to move · Mouse to look · {use} to interact', sprint: 'Hold {sprint} to sprint · {crouch} to crouch and move quietly', gate: 'Stay low, keep out of the light. From behind, hold {use} to put a guard to sleep.', torch: '{torch} for the flashlight. They can see it too.', gun: '{fire} to fire · {aim} to aim · {reload} to reload', med: '{med} to use a field dressing', swap: '{w1} pistol · {w2} carbine', time: 'The exercise starts at 06:00',
};
