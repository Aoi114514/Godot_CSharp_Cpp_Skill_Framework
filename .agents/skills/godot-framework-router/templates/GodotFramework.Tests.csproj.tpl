<Project Sdk="Microsoft.NET.Sdk">
  <!-- Standalone headless CLI test runner (`dotnet test Test/CSharpTests/`). NEVER tracked in Git! -->
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <LangVersion>14.0</LangVersion>
    <AssemblyName>GodotFramework.Tests</AssemblyName>
    <RootNamespace>GodotFramework.Tests</RootNamespace>
    <IsPackable>false</IsPackable>
    <IsTestProject>true</IsTestProject>
  </PropertyGroup>

  <ItemGroup>
    <PackageReference Include="Microsoft.NET.Test.Sdk" Version="17.12.0" />
    <PackageReference Include="xunit" Version="2.9.2" />
    <PackageReference Include="xunit.runner.visualstudio" Version="2.8.2" />
  </ItemGroup>

  <ItemGroup>
    <ProjectReference Include="../../__ASSEMBLY_NAME__.csproj" />
  </ItemGroup>
</Project>
