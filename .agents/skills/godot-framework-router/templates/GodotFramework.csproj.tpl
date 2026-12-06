<Project Sdk="Godot.NET.Sdk/__GODOT_SDK_VERSION__">
  <!-- Common compiler (net10.0 / C# 14), unsafe, nullable, InternalsVisibleTo & DefaultItemExcludes live in root Directory.Build.props -->
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <EnableDynamicLoading>true</EnableDynamicLoading>
    <RollForward>LatestMajor</RollForward>
    <RootNamespace>__ROOT_NAMESPACE__</RootNamespace>
  </PropertyGroup>

  <!-- Never compile standalone xUnit/NUnit test suites inside the main Godot assembly -->
  <ItemGroup>
    <Compile Remove="Test/CSharpTests/**/*.cs" />
    <None Remove="Test/CSharpTests/**/*" />
  </ItemGroup>

  <!-- STRICT ISOLATION: Strip all local Test/ sandboxes & Editor-only addons from ExportRelease builds -->
  <ItemGroup Condition="'$(Configuration)' == 'ExportRelease'">
    <Compile Remove="Test/**/*.cs" />
    <None Remove="Test/**/*" />
    <Compile Remove="addons/**/*.cs" />
  </ItemGroup>
</Project>
