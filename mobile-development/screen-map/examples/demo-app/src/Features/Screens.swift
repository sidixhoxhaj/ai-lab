import SwiftUI

struct HomeScreen: View {
    var body: some View {
        ScrollView {
            TitleLabel()
            ListRow().cardStyle()
            ListRow()
            PrimaryButton()
        }
        .pageFrame()
    }
}

struct SearchSheet: View {
    var body: some View {
        VStack { SearchField(); ListRow() }.sheetRoot()
    }
}

struct LibraryScreen: View {
    var body: some View {
        VStack { SearchField(); ListRow(); ListRow() }.pageFrame()
    }
}

struct ItemScreen: View {
    var body: some View { ItemHeader() }
}

private struct ItemHeader: View {
    var body: some View { VStack { Avatar(); TitleLabel() } }
}

struct SettingsScreen: View {
    var body: some View {
        List { SettingsToggle(); SettingsToggle(); ListRow() }.pageFrame()
    }
}

struct ThemeScreen: View {
    var body: some View { ThemePreview() }
}

private struct ThemePreview: View { var body: some View { Rectangle() } }
