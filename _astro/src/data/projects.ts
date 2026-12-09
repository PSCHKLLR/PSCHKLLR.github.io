export const projects = [
  {
    slug: 'flutter_true_time',
    title: 'flutter_true_time',
    description: 'Reliable time synchronization for cross-platform Flutter applications.',
    status: 'Published',
    icon: 'clock',
    source: 'https://github.com/PSCHKLLR/flutter_true_time',
    package: 'https://pub.dev/packages/flutter_true_time',
  },
  {
    slug: 'secure_scramble_keypad',
    title: 'Secure Scramble Keypad',
    description: 'A randomized PIN keypad for Flutter with native screen privacy controls.',
    status: 'In development',
    icon: 'shield',
    source: 'https://github.com/PSCHKLLR/secure_scramble_keypad',
  },
  {
    slug: 'live_note_editor',
    title: 'Live Note Editor',
    description: 'A Flutter editor for styled plain text and Markdown source.',
    status: 'In development',
    icon: 'document',
  },
  {
    slug: 'interactive_sparkline_chart',
    title: 'Interactive Sparkline',
    description: 'Custom rendering and interactive charts.',
    status: 'In development',
    icon: 'chart',
  },
  {
    slug: 'kinconnect',
    title: 'KinConnect',
    description: 'A hybrid elder care app.',
    status: 'In development',
    icon: 'heart',
  },
] as const;

export const projectUrl = (slug: string) => `/docs/${slug}/`;
