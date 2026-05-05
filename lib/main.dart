import 'package:flutter/material.dart';

void main() {
  runApp(const MissaApp());
}

class MissaApp extends StatelessWidget {
  const MissaApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Missa App',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF1E3A5F)),
        useMaterial3: true,
      ),
      home: const HomePage(),
    );
  }
}

enum EventType { missa, confissao }

class Church {
  final int id;
  final String nome;
  final String tipo; // paroquia | capela
  final String endereco;
  final String bairro;
  final String cidade;
  final double distanciaKm;
  final String? paroquiaVinculada;
  final List<String> missas;
  final List<String> confissoes;
  final String ultimaAtualizacao;

  const Church({
    required this.id,
    required this.nome,
    required this.tipo,
    required this.endereco,
    required this.bairro,
    required this.cidade,
    required this.distanciaKm,
    required this.paroquiaVinculada,
    required this.missas,
    required this.confissoes,
    required this.ultimaAtualizacao,
  });
}

class NearbyEvent {
  final Church igreja;
  final String horario;
  final EventType tipo;

  const NearbyEvent({
    required this.igreja,
    required this.horario,
    required this.tipo,
  });
}

const List<Church> mockChurches = [
  Church(
    id: 1,
    nome: 'Paróquia São Sebastião',
    tipo: 'paroquia',
    endereco: 'Setor Central, Gama, DF',
    bairro: 'Setor Central',
    cidade: 'Gama',
    distanciaKm: 1.2,
    paroquiaVinculada: null,
    missas: ['Hoje • 19:00', 'Domingo • 08:00', 'Domingo • 18:00'],
    confissoes: ['Sábado • 16:00', 'Quarta • 19:30'],
    ultimaAtualizacao: 'Atualizado há 2 dias',
  ),
  Church(
    id: 2,
    nome: 'Capela Nossa Senhora de Fátima',
    tipo: 'capela',
    endereco: 'Setor Leste, Gama, DF',
    bairro: 'Setor Leste',
    cidade: 'Gama',
    distanciaKm: 2.4,
    paroquiaVinculada: 'Paróquia São Sebastião',
    missas: ['Hoje • 20:00', 'Domingo • 09:00'],
    confissoes: ['Sexta • 18:30'],
    ultimaAtualizacao: 'Atualizado há 5 dias',
  ),
  Church(
    id: 3,
    nome: 'Paróquia Nossa Senhora Aparecida',
    tipo: 'paroquia',
    endereco: 'Setor Sul, Gama, DF',
    bairro: 'Setor Sul',
    cidade: 'Gama',
    distanciaKm: 3.1,
    paroquiaVinculada: null,
    missas: ['Hoje • 18:30', 'Domingo • 07:30', 'Domingo • 19:00'],
    confissoes: ['Hoje • 17:30', 'Sábado • 15:00'],
    ultimaAtualizacao: 'Atualizado ontem',
  ),
];

class HomePage extends StatefulWidget {
  const HomePage({super.key});

  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  EventType selectedType = EventType.missa;

  String userLocationLabel = 'Gama, DF';
  String userLocationDetail = 'Próximo ao Setor Central';

  NearbyEvent get nearestMass {
    final sorted = [...mockChurches]..sort((a, b) => a.distanciaKm.compareTo(b.distanciaKm));
    final church = sorted.firstWhere((c) => c.missas.isNotEmpty);
    return NearbyEvent(
      igreja: church,
      horario: church.missas.first,
      tipo: EventType.missa,
    );
  }

  NearbyEvent get nearestConfession {
    final sorted = [...mockChurches]..sort((a, b) => a.distanciaKm.compareTo(b.distanciaKm));
    final church = sorted.firstWhere((c) => c.confissoes.isNotEmpty);
    return NearbyEvent(
      igreja: church,
      horario: church.confissoes.first,
      tipo: EventType.confissao,
    );
  }

  NearbyEvent get highlightedEvent {
    return selectedType == EventType.missa ? nearestMass : nearestConfession;
  }

  List<Church> get nearbyChurches {
    final sorted = [...mockChurches]..sort((a, b) => a.distanciaKm.compareTo(b.distanciaKm));
    return sorted;
  }

  String get selectedLabel {
    return selectedType == EventType.missa ? 'Missas' : 'Confissões';
  }

  @override
  Widget build(BuildContext context) {
    final featured = highlightedEvent;

    return Scaffold(
      backgroundColor: const Color(0xFFF6F7F9),
      body: SafeArea(
        child: Column(
          children: [
            Expanded(
              child: ListView(
                padding: const EdgeInsets.fromLTRB(16, 12, 16, 24),
                children: [
                  _LocationCard(
                    cidade: userLocationLabel,
                    detalhe: userLocationDetail,
                  ),
                  const SizedBox(height: 18),
                  Center(
                    child: Container(
                      padding: const EdgeInsets.all(4),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(18),
                        boxShadow: const [
                          BoxShadow(
                            blurRadius: 12,
                            color: Color(0x11000000),
                            offset: Offset(0, 4),
                          ),
                        ],
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          _SegmentButton(
                            text: 'Missas',
                            selected: selectedType == EventType.missa,
                            onTap: () {
                              setState(() {
                                selectedType = EventType.missa;
                              });
                            },
                          ),
                          _SegmentButton(
                            text: 'Confissões',
                            selected: selectedType == EventType.confissao,
                            onTap: () {
                              setState(() {
                                selectedType = EventType.confissao;
                              });
                            },
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 20),
                  _FeaturedCard(
                    selectedLabel: selectedLabel,
                    event: featured,
                  ),
                  const SizedBox(height: 16),
                  _MapPreviewCard(
                    selectedLabel: selectedLabel,
                    userLocationLabel: userLocationLabel,
                    event: featured,
                  ),
                  const SizedBox(height: 22),
                  Text(
                    'Igrejas próximas',
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                          fontWeight: FontWeight.w700,
                        ),
                  ),
                  const SizedBox(height: 12),
                  ...nearbyChurches.map(
                    (church) => Padding(
                      padding: const EdgeInsets.only(bottom: 12),
                      child: _ChurchListCard(
                        church: church,
                        selectedType: selectedType,
                        onTap: () {
                          Navigator.push(
                            context,
                            MaterialPageRoute(
                              builder: (_) => ChurchDetailPage(church: church),
                            ),
                          );
                        },
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const _BottomNavBar(),
          ],
        ),
      ),
    );
  }
}

class _LocationCard extends StatelessWidget {
  final String cidade;
  final String detalhe;

  const _LocationCard({
    required this.cidade,
    required this.detalhe,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: const Color(0xFF1E3A5F),
        borderRadius: BorderRadius.circular(24),
      ),
      child: Row(
        children: [
          Container(
            width: 46,
            height: 46,
            decoration: BoxDecoration(
              color: Colors.white.withOpacity(0.15),
              borderRadius: BorderRadius.circular(14),
            ),
            child: const Icon(Icons.location_on_outlined, color: Colors.white),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Sua localização',
                  style: TextStyle(
                    color: Colors.white70,
                    fontSize: 12,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  cidade,
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 20,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                Text(
                  detalhe,
                  style: const TextStyle(
                    color: Colors.white70,
                    fontSize: 13,
                  ),
                ),
              ],
            ),
          ),
          const Icon(Icons.my_location, color: Colors.white),
        ],
      ),
    );
  }
}

class _SegmentButton extends StatelessWidget {
  final String text;
  final bool selected;
  final VoidCallback onTap;

  const _SegmentButton({
    required this.text,
    required this.selected,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    return InkWell(
      borderRadius: BorderRadius.circular(14),
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 12),
        decoration: BoxDecoration(
          color: selected ? const Color(0xFF1E3A5F) : Colors.transparent,
          borderRadius: BorderRadius.circular(14),
        ),
        child: Text(
          text,
          style: TextStyle(
            color: selected ? Colors.white : const Color(0xFF1E3A5F),
            fontWeight: FontWeight.w700,
          ),
        ),
      ),
    );
  }
}

class _FeaturedCard extends StatelessWidget {
  final String selectedLabel;
  final NearbyEvent event;

  const _FeaturedCard({
    required this.selectedLabel,
    required this.event,
  });

  @override
  Widget build(BuildContext context) {
    final bool isMissa = event.tipo == EventType.missa;

    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(24),
        boxShadow: const [
          BoxShadow(
            blurRadius: 14,
            color: Color(0x11000000),
            offset: Offset(0, 5),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            '$selectedLabel mais próxima',
            style: const TextStyle(
              color: Color(0xFF6B7280),
              fontSize: 13,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: 10),
          Text(
            event.igreja.nome,
            style: const TextStyle(
              fontSize: 20,
              fontWeight: FontWeight.w800,
              color: Color(0xFF111827),
            ),
          ),
          const SizedBox(height: 6),
          Text(
            event.igreja.endereco,
            style: const TextStyle(
              fontSize: 14,
              color: Color(0xFF6B7280),
            ),
          ),
          const SizedBox(height: 14),
          Row(
            children: [
              _InfoPill(
                icon: isMissa ? Icons.church_outlined : Icons.volunteer_activism_outlined,
                text: event.horario,
              ),
              const SizedBox(width: 8),
              _InfoPill(
                icon: Icons.near_me_outlined,
                text: '${event.igreja.distanciaKm.toStringAsFixed(1)} km',
              ),
            ],
          ),
          const SizedBox(height: 14),
          Text(
            event.igreja.ultimaAtualizacao,
            style: const TextStyle(
              fontSize: 12,
              color: Color(0xFF9CA3AF),
            ),
          ),
        ],
      ),
    );
  }
}

class _MapPreviewCard extends StatelessWidget {
  final String selectedLabel;
  final String userLocationLabel;
  final NearbyEvent event;

  const _MapPreviewCard({
    required this.selectedLabel,
    required this.userLocationLabel,
    required this.event,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      height: 220,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        gradient: const LinearGradient(
          colors: [Color(0xFFDCE8F5), Color(0xFFF2F5F9)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(24),
      ),
      child: Stack(
        children: [
          Positioned.fill(
            child: Opacity(
              opacity: 0.18,
              child: CustomPaint(
                painter: _MapGridPainter(),
              ),
            ),
          ),
          Positioned(
            top: 12,
            left: 12,
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              decoration: BoxDecoration(
                color: Colors.white.withOpacity(0.92),
                borderRadius: BorderRadius.circular(14),
              ),
              child: Text(
                'Mapa: $selectedLabel ao redor de $userLocationLabel',
                style: const TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w700,
                  color: Color(0xFF1E3A5F),
                ),
              ),
            ),
          ),
          const Positioned(
            left: 40,
            top: 110,
            child: _MapPin(
              icon: Icons.person_pin_circle,
              color: Color(0xFF1E3A5F),
              label: 'Você',
            ),
          ),
          Positioned(
            right: 38,
            top: 70,
            child: _MapPin(
              icon: event.tipo == EventType.missa ? Icons.church : Icons.volunteer_activism,
              color: event.tipo == EventType.missa ? const Color(0xFF0F766E) : const Color(0xFF7C3AED),
              label: event.igreja.nome,
            ),
          ),
          Positioned(
            bottom: 14,
            left: 14,
            right: 14,
            child: Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: Colors.white.withOpacity(0.96),
                borderRadius: BorderRadius.circular(18),
              ),
              child: Text(
                'Ao trocar entre Missas e Confissões, o recorte e o destaque do mapa mudam automaticamente.',
                style: const TextStyle(
                  fontSize: 13,
                  color: Color(0xFF374151),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _ChurchListCard extends StatelessWidget {
  final Church church;
  final EventType selectedType;
  final VoidCallback onTap;

  const _ChurchListCard({
    required this.church,
    required this.selectedType,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final mainInfo = selectedType == EventType.missa
        ? (church.missas.isNotEmpty ? church.missas.first : 'Sem missas cadastradas')
        : (church.confissoes.isNotEmpty ? church.confissoes.first : 'Sem confissões cadastradas');

    return InkWell(
      borderRadius: BorderRadius.circular(22),
      onTap: onTap,
      child: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(22),
          boxShadow: const [
            BoxShadow(
              blurRadius: 12,
              color: Color(0x10000000),
              offset: Offset(0, 4),
            ),
          ],
        ),
        child: Row(
          children: [
            Container(
              width: 52,
              height: 52,
              decoration: BoxDecoration(
                color: const Color(0xFFE8EEF5),
                borderRadius: BorderRadius.circular(16),
              ),
              child: Icon(
                church.tipo == 'capela' ? Icons.account_balance_outlined : Icons.church_outlined,
                color: const Color(0xFF1E3A5F),
              ),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    church.nome,
                    style: const TextStyle(
                      fontWeight: FontWeight.w800,
                      fontSize: 16,
                    ),
                  ),
                  const SizedBox(height: 3),
                  Text(
                    '${church.bairro} • ${church.cidade}',
                    style: const TextStyle(
                      color: Color(0xFF6B7280),
                      fontSize: 13,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    mainInfo,
                    style: const TextStyle(
                      color: Color(0xFF111827),
                      fontWeight: FontWeight.w600,
                      fontSize: 13,
                    ),
                  ),
                  if (church.tipo == 'capela' && church.paroquiaVinculada != null) ...[
                    const SizedBox(height: 4),
                    Text(
                      'Vinculada a ${church.paroquiaVinculada}',
                      style: const TextStyle(
                        color: Color(0xFF6B7280),
                        fontSize: 12,
                      ),
                    ),
                  ],
                ],
              ),
            ),
            Column(
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                Text(
                  '${church.distanciaKm.toStringAsFixed(1)} km',
                  style: const TextStyle(
                    fontWeight: FontWeight.w700,
                    color: Color(0xFF1E3A5F),
                  ),
                ),
                const SizedBox(height: 10),
                const Icon(Icons.chevron_right),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class ChurchDetailPage extends StatelessWidget {
  final Church church;

  const ChurchDetailPage({super.key, required this.church});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(church.nome)),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          Container(
            padding: const EdgeInsets.all(18),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(24),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  church.nome,
                  style: const TextStyle(
                    fontSize: 22,
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 8),
                Text(church.endereco),
                const SizedBox(height: 8),
                Text('Tipo: ${church.tipo}'),
                if (church.paroquiaVinculada != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 6),
                    child: Text('Paróquia vinculada: ${church.paroquiaVinculada}'),
                  ),
                const SizedBox(height: 10),
                Text(
                  church.ultimaAtualizacao,
                  style: const TextStyle(color: Color(0xFF6B7280)),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          _DetailSection(
            title: 'Missas',
            items: church.missas,
            icon: Icons.church_outlined,
          ),
          const SizedBox(height: 16),
          _DetailSection(
            title: 'Confissões',
            items: church.confissoes,
            icon: Icons.volunteer_activism_outlined,
          ),
        ],
      ),
    );
  }
}

class _DetailSection extends StatelessWidget {
  final String title;
  final List<String> items;
  final IconData icon;

  const _DetailSection({
    required this.title,
    required this.items,
    required this.icon,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(18),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(24),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(icon, color: const Color(0xFF1E3A5F)),
              const SizedBox(width: 8),
              Text(
                title,
                style: const TextStyle(
                  fontSize: 18,
                  fontWeight: FontWeight.w800,
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          if (items.isEmpty)
            const Text('Nenhuma informação cadastrada.')
          else
            ...items.map(
              (item) => Container(
                width: double.infinity,
                margin: const EdgeInsets.only(bottom: 10),
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: const Color(0xFFF6F7F9),
                  borderRadius: BorderRadius.circular(16),
                ),
                child: Text(
                  item,
                  style: const TextStyle(fontWeight: FontWeight.w600),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

class _InfoPill extends StatelessWidget {
  final IconData icon;
  final String text;

  const _InfoPill({
    required this.icon,
    required this.text,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 11, vertical: 9),
      decoration: BoxDecoration(
        color: const Color(0xFFF3F4F6),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 16, color: const Color(0xFF1E3A5F)),
          const SizedBox(width: 6),
          Text(
            text,
            style: const TextStyle(
              fontWeight: FontWeight.w700,
              fontSize: 12,
            ),
          ),
        ],
      ),
    );
  }
}

class _MapPin extends StatelessWidget {
  final IconData icon;
  final Color color;
  final String label;

  const _MapPin({
    required this.icon,
    required this.color,
    required this.label,
  });

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Icon(icon, color: color, size: 34),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
          decoration: BoxDecoration(
            color: Colors.white.withOpacity(0.95),
            borderRadius: BorderRadius.circular(999),
          ),
          child: Text(
            label,
            style: const TextStyle(
              fontSize: 11,
              fontWeight: FontWeight.w700,
            ),
          ),
        ),
      ],
    );
  }
}

class _MapGridPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = const Color(0xFF1E3A5F).withOpacity(0.18)
      ..strokeWidth = 1;

    const step = 28.0;

    for (double x = 0; x < size.width; x += step) {
      canvas.drawLine(Offset(x, 0), Offset(x, size.height), paint);
    }

    for (double y = 0; y < size.height; y += step) {
      canvas.drawLine(Offset(0, y), Offset(size.width, y), paint);
    }
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class _BottomNavBar extends StatelessWidget {
  const _BottomNavBar();

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.fromLTRB(14, 10, 14, 18),
      decoration: const BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.vertical(top: Radius.circular(26)),
        boxShadow: [
          BoxShadow(
            blurRadius: 20,
            color: Color(0x14000000),
            offset: Offset(0, -4),
          ),
        ],
      ),
      child: const Row(
        mainAxisAlignment: MainAxisAlignment.spaceAround,
        children: [
          _NavItem(icon: Icons.home_filled, label: 'Início', selected: true),
          _NavItem(icon: Icons.map_outlined, label: 'Mapa', selected: false),
          _NavItem(icon: Icons.add_circle_outline, label: 'Adicionar', selected: false),
          _NavItem(icon: Icons.person_outline, label: 'Perfil', selected: false),
        ],
      ),
    );
  }
}

class _NavItem extends StatelessWidget {
  final IconData icon;
  final String label;
  final bool selected;

  const _NavItem({
    required this.icon,
    required this.label,
    required this.selected,
  });

  @override
  Widget build(BuildContext context) {
    final color = selected ? const Color(0xFF1E3A5F) : const Color(0xFF9CA3AF);

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, color: color),
        const SizedBox(height: 4),
        Text(
          label,
          style: TextStyle(
            color: color,
            fontSize: 12,
            fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
          ),
        ),
      ],
    );
  }
}