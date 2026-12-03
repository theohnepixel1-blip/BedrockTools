#include "quickloot.hpp"

#include <armor_durability_status/events/EventBus.hpp>
#include <armor_durability_status/memory/Signatures.hpp>
#include <limits>

QuickLootModule::QuickLootModule()
    : Module("Quick Loot", "Moves tapped item stacks from a container into your inventory.") {}

void QuickLootModule::onInit() {
    m_handleAutoPlace = reinterpret_cast<HandleAutoPlaceFn>(
        armor_durability_status::memory::resolve(armor_durability_status::memory::SignatureId::ContainerScreenControllerHandleAutoPlace)
    );

    armor_durability_status::events::bus().subscribe<armor_durability_status::events::ContainerSlotSelectedEvent>(
        [this](auto& event) {
            if (event.afterSelection || !enabled || !m_handleAutoPlace || m_transferring || !event.controller ||
                event.index < 0 || event.collectionName != "container_items") return;
            m_transferring = true;
            struct TransferGuard {
                bool& active;
                ~TransferGuard() { active = false; }
            } guard{m_transferring};
            m_handleAutoPlace(event.controller, std::numeric_limits<int>::max(), event.collectionName, event.index);
            event.cancel();
        },
        armor_durability_status::events::EventPriority::First
    );
}
