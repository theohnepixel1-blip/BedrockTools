#include "autosprint.hpp"
#include <armor_durability_status/events/EventBus.hpp>
#include <armor_durability_status/sdk/input/MoveInput.hpp>

AutoSprintModule::AutoSprintModule()
    : Module("AutoSprint", "Holds Minecraft's native sprint input for you.") {}

void AutoSprintModule::onInit() {
    armor_durability_status::events::bus().subscribe<armor_durability_status::events::LocalPlayerPreTickEvent>([this](auto& event) {
        if (!enabled || !event.player) return;
        auto* input = armor_durability_status::sdk::moveInputComponent(event.player);
        if (!input) return;
        input->mRawInputState.set(MoveInputState::Flag::SprintDown, true);
    }, armor_durability_status::events::EventPriority::First);
}
